"""Synthetic unit identity, audit and entry regressions for 7B.1."""
import json
from io import StringIO
from types import SimpleNamespace
from unittest.mock import patch

from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from core.audit import StaleRecord, correct_record, create_record, snapshot
from core.models import RecordAudit
from . import test_structured_storage as storage, test_submissions as submissions
from .bundled_catalog import BUNDLED_TESTS
from .models import LabResult
from .unit_registry_v1 import Unit, build_registry, resolve
from .unit_review import CATALOG, COVERAGE, review_unit, stored_review
from .voiding import void_result


class RegistryTests(SimpleTestCase):
    def test_exact_spellings_only(self):
        for raw in ('µmol/L', 'μmol/L', 'umol/L', '  μmol/L '):
            self.assertEqual(resolve(raw)[1].key, 'umol_l')
        for raw in ('UMOL/L', 'μmol/l', 'u mol/L', 'µmol／L', 'x' * 100):
            self.assertEqual(resolve(raw), ('unknown', None))
        self.assertEqual(resolve('  '), ('missing', None))
        self.assertEqual(resolve('U'), ('ambiguous', None))
        for raw in (None, 1, 'a' * 101):
            with self.assertRaises(ValueError):
                resolve(raw)

    def test_conflicts(self):
        one = Unit('one', 'X', 'time', ('x',))
        for other in (one, Unit('two', 'x', 'time'), Unit('two', 'Y', 'time', ('X',)),
                      Unit('two', 'U', 'time'), Unit('two', ' Y', 'time')):
            with self.assertRaises(ValueError):
                build_registry([one, other])

    def test_complete_policy_and_advisory_fit(self):
        self.assertEqual(len(COVERAGE), len(BUNDLED_TESTS))
        for item in BUNDLED_TESTS:
            policy, expected = COVERAGE[item.code]
            self.assertIn(policy, ('unitless', 'suggested', 'review', 'no_rule'))
            self.assertEqual(len(expected), len(item.suggested_units))
            test = SimpleNamespace(pk=1, code=item.code, name=item.name)
            for raw in item.suggested_units:
                self.assertEqual(review_unit(test, raw)['fit'], 'listed')
        test = SimpleNamespace(pk=1, code='COAG_INR', name=CATALOG['COAG_INR'].name)
        self.assertEqual(review_unit(test, '')['fit'], 'not_applicable')
        self.assertEqual(review_unit(test, 's')['fit'], 'unexpected')
        test.name = 'Different definition'
        self.assertEqual(review_unit(test, 's')['fit'], 'review')


class UnitStorageTests(TestCase):
    setUpTestData = classmethod(storage.StructuredStorageTests.setUpTestData.__func__)
    row = storage.StructuredStorageTests.row

    def test_raw_round_trip_and_no_inferred_identity(self):
        for raw, key in [('µmol/L', 'umol_l'), (' μmol/L ', 'umol_l'), ('umol/L', 'umol_l'),
                         ('U', None), ('unlisted', None), ('', None)]:
            row = create_record(self.row(unit=raw), self.actor)
            row.refresh_from_db()
            self.assertEqual((row.unit, row.reviewed_unit['key']), (raw, key))
            self.assertEqual(row.reviewed_unit['fit'], 'custom')
            self.assertEqual((row.value, row.number_text), ('  1.00 ', '1'))

    def test_reject_injection_and_detect_damage(self):
        row = self.row(unit='s')
        row.unit_review = review_unit(self.lab, 's')
        with self.assertRaises(ValidationError):
            create_record(row, self.actor)
        for raw, pk, data in [('S', self.lab.pk, row.unit_review), ('s', self.lab.pk + 1, row.unit_review),
                              ('s', self.lab.pk, []), ('s', self.lab.pk, dict(row.unit_review, fit='listed'))]:
            self.assertEqual(stored_review(raw, pk, data), {'invalid': True})
        row.unit = 'other'
        with self.assertRaises(ValidationError):
            row.full_clean()

    def test_correction_stale_and_rollback(self):
        row = create_record(self.row(unit='s'), self.actor)
        before = snapshot(row)
        self.client.force_login(self.actor)
        url = reverse('labs:result_corrections', args=[self.patient.pk, row.pk])
        response = self.client.post(url, dict(test_date=row.test_date.isoformat(), value=row.value,
            unit=' μmol/L ', result_kind='numeric', revision=0, reason='Check source', unit_review='bad'))
        self.assertEqual(response.status_code, 302)
        row.refresh_from_db()
        self.assertEqual((row.unit, row.reviewed_unit['key'], row.number_text), (' μmol/L ', 'umol_l', '1'))
        event = RecordAudit.objects.get(revision=1)
        self.assertEqual((event.before, event.after), (before, snapshot(row)))
        with self.assertRaises(StaleRecord):
            correct_record(LabResult, row.pk, 0, {'unit': 'U'}, 'Stale', self.actor)
        with patch('core.audit.log', side_effect=RuntimeError), self.assertRaises(RuntimeError):
            correct_record(LabResult, row.pk, 1, {'unit': 'U'}, 'Fail', self.actor)
        row.refresh_from_db()
        self.assertEqual((row.revision, snapshot(row)), (1, event.after))

    def test_inventory_and_legacy_edits_do_not_reprocess(self):
        legacy = self.row(unit='umol/L')
        legacy.save()
        row = create_record(self.row(unit='private text'), self.actor)
        void_result(actor=self.actor, patient_pk=self.patient.pk, result_pk=row.pk,
                    revision=0, reason='Synthetic duplicate')
        with patch('core.audit.review_unit', side_effect=AssertionError):
            changed = correct_record(LabResult, legacy.pk, 0, {'notes': 'edit'}, 'Note', self.actor)
        self.assertIsNone(changed.unit_review)
        self.assertNotIn('unit_review', snapshot(changed))
        self.client.force_login(self.actor)
        url = reverse('labs:result_report', args=[self.patient.pk, legacy.pk])
        with patch('labs.unit_review.resolve', side_effect=AssertionError):
            response = self.client.get(url)
        self.assertContains(response, 'umol/L')
        self.assertContains(response, 'Unit not reviewed.')
        before = list(LabResult.objects.order_by('pk').values())
        output = StringIO()
        with patch('labs.unit_review.resolve', side_effect=AssertionError):
            call_command('summarize_units', stdout=output)
        report = json.loads(output.getvalue())
        self.assertEqual(report['active']['unreviewed'], 1)
        self.assertEqual(report['voided']['identity_unknown'], 1)
        self.assertNotIn('private text', output.getvalue())
        self.assertEqual(before, list(LabResult.objects.order_by('pk').values()))


class UnitEntryTests(TestCase):
    setUp = submissions.SubmissionTests.setUp
    single = submissions.SubmissionTests.single
    payload = submissions.SubmissionTests.payload
    counts = submissions.SubmissionTests.counts

    def test_single_stale_unit_and_rules(self):
        url, data = self.single()
        data.update(unit='umol/L', action='preview')
        response = self.client.post(url, data)
        data.update(action='confirm', review_proof=response.context['review_proof'])
        self.assertContains(self.client.post(url, dict(data, unit='µmol/L')), 'confirm again')
        with patch('labs.unit_review.RULES', 'suggestions:2'):
            self.assertContains(self.client.post(url, data), 'confirm again')
        self.assertEqual(self.counts(), (0, 0, 0, 0))
        self.assertEqual(self.client.post(url, data).status_code, 302)
        self.assertEqual(LabResult.objects.get().unit_review, response.context['preview']['unit_review'])
        self.assertEqual(self.client.post(url, data).status_code, 409)

    def test_mixed_report_isolated_rows(self):
        self.a.code = 'CHEM_CREATININE'
        self.a.name = CATALOG[self.a.code].name
        self.a.save()
        data = self.payload('review')
        data.update({'results-0-unit': 's', 'results-1-value': '9', 'results-1-unit': ' <local> ',
                     'results-1-unit_review': 'forged'})
        response = self.client.post(self.url, data)
        self.assertContains(response, 'Unexpected unit')
        self.assertContains(response, 'Custom test')
        self.assertNotContains(response, '<local>')
        previews = {r['lab_test'].pk: r['preview']['unit_review'] for r in response.context['review_rows']}
        self.assertEqual(self.counts(), (0, 0, 0, 0))
        data.update(action='confirm', review_proof=response.context['review_proof'])
        self.assertEqual(self.client.post(self.url, data).status_code, 302)
        self.assertEqual(dict(LabResult.objects.values_list('lab_test_id', 'unit_review')), previews)
        self.assertEqual(LabResult.objects.get(lab_test=self.b).unit, ' <local> ')
