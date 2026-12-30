"""Synthetic acceptance cases for 7B.3. No installed catalogue required."""
import json
from datetime import date
from io import StringIO

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils import timezone

from core.audit import correct_record, create_record, snapshot
from core.models import RecordAudit
from patients.models import Patient
from . import test_submissions as submissions
from .models import LabReport, LabResult, LabTest
from .reference_evaluation import evaluate
from .reference_ranges import matches_reference, parse_reference
from .unit_review import CATALOG


class ReferenceParserTests(SimpleTestCase):
    def test_localized_signed_bounds_and_context(self):
        raw = ' age=۰–۱۷ years & Female: [−۲٫۵,٣) g/L;18-99 years: ≥۴ '
        data = parse_reference(raw)
        self.assertEqual((data['original'], data['status']), (raw, 'parsed'))
        part = data['ranges'][0]
        self.assertEqual(part['conditions'], {'age': [0, 17], 'sex': 'female'})
        self.assertEqual((part['lower'], part['upper'], part['unit']), ('-2.5', '3', 'g/L'))
        self.assertTrue(matches_reference(raw, data))
        part['lower_closed'] = 1
        self.assertFalse(matches_reference(raw, data))

    def test_uncertain_sources(self):
        for raw, status in [(' ', 'missing'), ('10–4', 'invalid'), ('(5,5]', 'invalid'),
                            ('male & sex=male: <4', 'invalid'), ('1-2;3-4', 'ambiguous'),
                            ('see appendix', 'unsupported'), ('1-2;garbled', 'unsupported')]:
            with self.subTest(raw=raw):
                data = parse_reference(raw)
                self.assertEqual((data['status'], data['original']), (status, raw))
        self.assertEqual(parse_reference('Negative')['ranges'][0]['kind'], 'qualitative')


class EvaluationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.actor = get_user_model().objects.create_superuser(username='ref-review', password=None)
        cls.patient = Patient.objects.create(full_name='Synthetic', date_of_birth=date(2000, 1, 2),
                                             sex_assigned_at_birth='female')
        cls.tests = {code: LabTest.objects.create(code=code, name=CATALOG[code].name)
                     for code in ('CBC_HGB', 'COAG_INR', 'GLUCOSE_FASTING')}

    def row(self, raw, value='5', unit='g/dL', code='CBC_HGB', **kwargs):
        return create_record(LabResult(patient=self.patient, lab_test=self.tests[code],
            test_date=date(2020, 1, 1), result_kind='numeric', value=value, unit=unit,
            reference_range=raw, **kwargs), self.actor)

    def test_boundaries(self):
        for raw, expected in [('<5', 'Above'), ('≤5', 'Within'), ('>5', 'Below'),
                              ('>=5', 'Within'), ('4-5', 'Within'), ('5–6', 'Within'),
                              ('[4,5)', 'Above'), ('(5,6]', 'Below'), ('-5--2', 'Above')]:
            with self.subTest(raw=raw):
                self.assertEqual(evaluate(self.row(raw)).status, expected + ' reported range')

    def test_exact_product_and_units(self):
        position = evaluate(self.row('≤1.234 g/L', value='0.12345'))
        self.assertEqual(position.status, 'Above reported range')
        self.assertIn('1.2345', position.reason)
        self.assertIn('HGB-DL-L:1', position.reason)
        for row in (self.row('<6', unit=''), self.row('<6 s'),
                    self.row('<6 mmol/L', unit='mg/dL', code='GLUCOSE_FASTING')):
            self.assertEqual(evaluate(row).status, 'Incompatible unit')
        self.assertEqual(evaluate(self.row('<6', unit='', code='COAG_INR')).status, 'Within reported range')

    def test_not_numeric_or_uncertain(self):
        for row in (self.row('Negative'), self.row('10–4'), self.row('see appendix'),
                    self.row('<5', value='<5'), self.row('<5', value='2–4')):
            self.assertEqual(evaluate(row).status, 'Not evaluable')
        self.assertEqual(evaluate(self.row('1-3;4-6')).status, 'Ambiguous reference')

    def test_unique_selection_at_observation(self):
        row = self.row('20-99 years: <4;female & 0-19 years: <6')
        position = evaluate(row)
        self.assertEqual((position.selected, position.status), (2, 'Within reported range'))
        self.assertIn('age', position.selection)
        row.test_date = date(2020, 1, 2)
        self.assertEqual(evaluate(row).selected, 1)
        for day in (None, date(1999, 1, 1), date.max):
            row.test_date = day
            self.assertEqual(evaluate(row).status, 'Insufficient context')
        for raw, expected in [('male: <4', 'No applicable reference'),
                              ('female: <5;0-99 years: <7', 'Ambiguous reference'),
                              ('female: <5;fasting: <7', 'Insufficient context'),
                              ('method=A: <4', 'Insufficient context')]:
            self.assertEqual(evaluate(self.row(raw)).status, expected)

    def test_report_permissions_and_retirement(self):
        report = LabReport.objects.create(patient=self.patient, specimen='Serum', laboratory_name='Site A')
        row = self.row('lab=Site A & specimen=serum: <6', report=report)
        self.assertEqual(evaluate(row).status, 'Insufficient context')
        self.assertEqual(evaluate(row, report_access=True).status, 'Within reported range')
        report.replaced_by = LabReport.objects.create(patient=self.patient)
        self.assertEqual(evaluate(row, report_access=True).status, 'Not evaluable')
        row = self.row('<6')
        row.voided_at = timezone.now()
        self.assertEqual(evaluate(row).status, 'Not evaluable')

    def test_audit_and_corrections(self):
        row = self.row(' 4-6 ', laboratory_flag=' H ')
        for changes, status in [({'reference_range': '<5'}, 'Above reported range'),
                                ({'value': '4'}, 'Within reported range'),
                                ({'unit': 's'}, 'Incompatible unit')]:
            before = snapshot(row)
            row = correct_record(LabResult, row.pk, row.revision, changes, 'Synthetic correction', self.actor)
            event = RecordAudit.objects.get(record_id=row.pk, revision=row.revision)
            self.assertEqual((event.before, event.after), (before, snapshot(row)))
            self.assertEqual(row.laboratory_flag, ' H ')
            self.assertEqual(evaluate(row).status, status)
        with self.assertRaises(ValidationError):
            self.row('<5', reference_review=parse_reference('<5'))

    def test_drift_and_private_inventory(self):
        row = self.row('method=PrivateExample: <4', laboratory_flag='PrivateFlag')
        LabResult.objects.filter(pk=row.pk).update(reference_range='≤5')
        row.refresh_from_db()
        self.assertEqual(evaluate(row).status, 'Not evaluable')
        with self.assertRaises(ValidationError):
            row.full_clean()
        out = StringIO()
        call_command('summarize_references', stdout=out)
        self.assertNotIn('Private', out.getvalue())
        self.assertEqual(json.loads(out.getvalue())['active'], {'total': 1, 'inconsistent': 1, 'flag_present': 1})
        self.assertEqual(RecordAudit.objects.count(), 1)


class ReferenceEntryTests(TestCase):
    payload = submissions.SubmissionTests.payload
    single = submissions.SubmissionTests.single

    def setUp(self):
        submissions.SubmissionTests.setUp(self)
        self.a = LabTest.objects.create(code='CBC_HGB', name=CATALOG['CBC_HGB'].name)

    def test_single_review_and_stale_context(self):
        url, data = self.single()
        data.update(action='preview', unit='g/dL', result_kind='numeric', reference_range=' 12-16 ',
                    laboratory_flag=' <H> ', reference_review='forged')
        response = self.client.post(url, data)
        self.assertContains(response, 'Within reported range')
        self.assertContains(response, '&lt;H&gt;')
        data.update(action='confirm', review_proof=response.context['review_proof'])
        Patient.objects.filter(pk=self.patient.pk).update(date_of_birth=date(1990, 1, 1))
        retry = self.client.post(url, data)
        self.assertContains(retry, 'Review changed or expired')
        self.assertFalse(LabResult.objects.exists())
        data.update(review_proof=retry.context['review_proof'])
        self.assertEqual(self.client.post(url, data).status_code, 302)
        row = LabResult.objects.get()
        self.assertEqual(row.reference_review, retry.context['preview']['reference_review'])
        self.assertEqual(row.laboratory_flag, ' <H> ')
        detail = self.client.get(reverse('labs:result_report', args=[self.patient.pk, row.pk]))
        self.assertEqual(detail.context['position'], retry.context['preview']['position'])
        self.assertContains(detail, '&lt;H&gt;')

    def test_report_review_and_permission_boundary(self):
        data = self.payload('review')
        data.update({'results-0-unit': 'g/dL', 'results-0-result_kind': 'numeric',
                     'results-0-reference_range': 'lab=Synthetic Laboratory: 10-15',
                     'results-0-laboratory_flag': 'High'})
        response = self.client.post(self.url, data)
        self.assertContains(response, 'Within reported range')
        preview = response.context['review_rows'][0]['preview']
        data.update(action='confirm', review_proof=response.context['review_proof'])
        self.assertEqual(self.client.post(self.url, data).status_code, 302)
        row = LabResult.objects.get()
        self.assertEqual(row.reference_review, preview['reference_review'])
        self.assertEqual(evaluate(row, report_access=True), preview['position'])
        detail = self.client.get(reverse('labs:report_detail', args=[self.patient.pk, row.report_id]))
        self.assertContains(detail, 'Within reported range')
        self.assertContains(detail, 'High')
        self.user.user_permissions.remove(Permission.objects.get(content_type__app_label='labs',
                                                                 codename='view_labreport'))
        result = self.client.get(reverse('labs:result_report', args=[self.patient.pk, row.pk]))
        self.assertContains(result, 'Insufficient context')
        self.assertNotContains(result, 'Within reported range')
