"""7B.2: synthetic observations only. No local catalogue installation required."""
from dataclasses import replace
from datetime import date
from decimal import Decimal, localcontext
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from core.audit import correct_record, create_record
from core.models import RecordAudit
from patients.models import Patient
from .conversion_rules_v1 import ACTIVE, Rule, index_rules
from .models import LabReport, LabResult, LabTest
from .unit_conversion import conversion_preview
from .unit_review import CATALOG
from .voiding import void_result


class RuleTests(SimpleTestCase):
    def test_registry_rejects_conflicts(self):
        first = ACTIVE[0]
        for change in (dict(identifier='OTHER:1'), dict(identifier='UNVERSIONED'),
                       dict(target='g_dl'), dict(reference=''),
                       dict(factor=Decimal('NaN')), dict(factor=Decimal('-1')),
                       dict(code='CUSTOM'), dict(kind='analyte'), dict(target='mmol_l')):
            with self.subTest(change=change), self.assertRaises(ValueError):
                index_rules((first, replace(first, **change)))
        with self.assertRaises(ValueError):
            index_rules((replace(first, code='GLUCOSE_FASTING', source='mg_dl', target='mmol_l'),))


class ConversionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.actor = get_user_model().objects.create_superuser(username='converter', password=None)
        cls.patient = Patient.objects.create(full_name='Synthetic', date_of_birth=date(1990, 1, 1))
        cls.hgb = LabTest.objects.create(code='CBC_HGB', name=CATALOG['CBC_HGB'].name)

    def observation(self, value='13.5', unit='g/dL', test=None, kind='numeric', report=None):
        return create_record(LabResult(patient=self.patient, test_date=date(2020, 1, 1),
            lab_test=test or self.hgb, value=value, unit=unit, result_kind=kind, report=report), self.actor)

    def url(self, row):
        return reverse('labs:result_report', args=[self.patient.pk, row.pk])

    def test_reference_and_round_trip(self):
        self.assertEqual({r.identifier for r in ACTIVE}, {'HGB-DL-L:1', 'HGB-L-DL:1'})
        forward = conversion_preview(self.observation(), ['g_l'])
        self.assertEqual((forward.calculated, forward.display), (Decimal('135'), '135'))
        reverse_result = conversion_preview(self.observation('135', 'g/L'), ['g_dl'])
        self.assertEqual(reverse_result.calculated, Decimal('13.5'))
        self.assertEqual(reverse_result.display, '13.5')

    def test_precision_boundaries(self):
        high = '9' * 38 + '.' + '9' * 38
        tiny = '0.' + '0' * 37 + '1'
        for unit, target, tie, larger, maximum, minimum in (
            ('g/dL', 'g_l', '0.12345', '0.12355', '9' * 39 + '.' + '9' * 37, '1E-37'),
            ('g/L', 'g_dl', '12.345', '12.355', '9' * 37 + '.' + '9' * 39, '1E-39'),
        ):
            for raw, exact, display in (('0', '0', '0'), (tie, '1.2345', '1.234'),
                                        (larger, '1.2355', '1.236'), ('-' + tie, '-1.2345', '-1.234'),
                                        (high, maximum, '1' + '0' * len(maximum.split('.')[0])),
                                        (tiny, minimum, format(Decimal(minimum), 'f'))):
                with self.subTest(unit=unit, raw=raw):
                    row = self.observation(raw, unit)
                    with localcontext() as context:
                        context.prec = 3
                        preview = conversion_preview(row, [target])
                    self.assertEqual(preview.calculated, Decimal(exact))
                    self.assertEqual(preview.display, display)
                    self.assertEqual(preview.rounded, Decimal(display) != Decimal(exact))

    def test_analyte_and_direction_are_explicit(self):
        code = 'GLUCOSE_FASTING'
        glucose = LabTest.objects.create(code=code, name=CATALOG[code].name)
        other = LabTest.objects.create(code='GLUCOSE_RANDOM', name=CATALOG['GLUCOSE_RANDOM'].name)
        source = self.observation('4', 'mg/dL', glucose)
        self.assertFalse(conversion_preview(source, ['mmol_l']).choices)
        # Deliberately artificial coefficient: only tests lookup, never a clinical rule.
        dummy = Rule('TEST:1', code, 'mg_dl', 'mmol_l', Decimal('2'), 'Synthetic only', 'analyte')
        with patch('labs.unit_conversion.RULES', index_rules((dummy,))):
            self.assertEqual(conversion_preview(source, ['mmol_l']).calculated, Decimal('8'))
            self.assertIsNone(conversion_preview(self.observation('4', 'mg/dL', other), ['mmol_l']).rule)
            self.assertIsNone(conversion_preview(self.observation('8', 'mmol/L', glucose), ['mg_dl']).rule)

    def test_unsupported_and_damaged(self):
        for row in (self.observation('<5'), self.observation('4–6'),
                    self.observation('Negative', kind='qualitative'), self.observation(unit=''),
                    self.observation(unit='U'), self.observation(unit='local'), self.observation(unit='s')):
            preview = conversion_preview(row, ['g_l'])
            self.assertTrue(preview.reason)
            self.assertIsNone(preview.calculated)
        for name, value in [('number_text', '99'), ('number_text', 'NaN'), ('rule_set_key', 'other:1'),
                            ('unit_review', None), ('unit_review', {}), ('unit', 'g/L')]:
            row = self.observation()
            setattr(row, name, value)
            self.assertIsNone(conversion_preview(row, ['g_l']).calculated)
        legacy = LabResult(patient=self.patient, lab_test=self.hgb, value='13.5', unit='g/dL')
        with patch('labs.structured_parser.derive', side_effect=AssertionError):
            self.assertIsNone(conversion_preview(legacy, ['g_l']).calculated)

    def test_same_units_do_not_grant_permission(self):
        other = LabTest.objects.create(code='CBC_MCHC', name=CATALOG['CBC_MCHC'].name)
        for row in (self.observation(test=other), self.observation(kind=''),
                    self.observation('NaN'), self.observation('9' * 39)):
            self.assertFalse(conversion_preview(row, ['g_l']).choices)
        row = self.observation()
        LabTest.objects.filter(pk=self.hgb.pk).update(name='Different test')
        row.refresh_from_db()
        self.assertIsNone(conversion_preview(row, ['g_l']).calculated)

    def test_read_only_and_corrections(self):
        row = self.observation('13.50005')
        self.client.force_login(self.actor)
        url = self.url(row)
        before = LabResult.objects.values().get(pk=row.pk)
        events = RecordAudit.objects.count()
        for _ in range(2):
            page = self.client.get(url, {'target': 'g_l', 'value': '777', 'factor': '99'})
            self.assertContains(page, 'Derived preview: 135 g/L')
            self.assertContains(page, 'HGB-DL-L:1')
            self.assertContains(page, 'conversion:1')
            self.assertContains(page, '135.0005')
            self.assertIn('no-store', page['Cache-Control'])
        self.assertNotContains(self.client.get(url), 'Derived preview:')
        self.assertEqual(before, LabResult.objects.values().get(pk=row.pk))
        self.assertEqual(events, RecordAudit.objects.count())
        correct_record(LabResult, row.pk, 0, {'value': '14'}, 'Source edit', self.actor)
        self.assertContains(self.client.get(url, {'target': 'g_l'}), 'Derived preview: 140 g/L')
        correct_record(LabResult, row.pk, 1, {'unit': 'g/L'}, 'Unit edit', self.actor)
        self.assertNotContains(self.client.get(url, {'target': 'g_l'}), 'Derived preview:')
        self.assertContains(self.client.get(url, {'target': 'g_dl'}), 'Derived preview: 1.4 g/dL')

    def test_access_and_target_tampering(self):
        row = self.observation()
        url = self.url(row)
        self.assertEqual(self.client.get(url, {'target': 'g_l'}).status_code, 302)
        self.client.force_login(get_user_model().objects.create_user(username='restricted'))
        self.assertEqual(self.client.get(url, {'target': 'g_l'}).status_code, 403)
        self.client.force_login(self.actor)
        wrong = reverse('labs:result_report', args=[self.patient.pk + 1, row.pk])
        self.assertEqual(self.client.get(wrong, {'target': 'g_l'}).status_code, 404)
        for target in ('mmol_l', 'g_dl', ['g_l', 'g_l'], 'HGB-DL-L:1'):
            page = self.client.get(url, {'target': target})
            self.assertContains(page, 'Destination not permitted.')
            self.assertNotContains(page, 'Derived preview:')

    def test_retired_rows(self):
        self.client.force_login(self.actor)
        row = self.observation()
        void_result(actor=self.actor, patient_pk=self.patient.pk, result_pk=row.pk,
                    revision=0, reason='Synthetic duplicate')
        report = LabReport.objects.create(patient=self.patient, report_number='Synthetic-A')
        linked = self.observation(report=report)
        self.assertContains(self.client.get(self.url(linked), {'target': 'g_l'}),
                            'Derived preview: 135 g/L')
        successor = LabReport.objects.create(patient=self.patient, report_number='Synthetic-B')
        LabReport.objects.filter(pk=report.pk).update(replaced_by=successor)
        for retired in (row, linked):
            page = self.client.get(self.url(retired), {'target': 'g_l'})
            self.assertNotContains(page, 'Unit conversion')
            self.assertNotContains(page, 'Derived preview:')
