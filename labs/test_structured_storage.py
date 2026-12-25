"""Synthetic fixtures only. Direct saves here exercise storage, not a production writer."""
from datetime import date

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase

from core.audit import correct_record, create_record, snapshot
from core.models import RecordAudit
from patients.models import Patient
from .forms import LabResultForm
from .models import LabResult, LabTest
from .structured_schema_v1 import FIELDS, REASONS
from .voiding import void_result


PROVENANCE = dict(parser_version=1, rule_set_key='base:1')
EXACT = dict(**PROVENANCE, parse_status='parsed', structured_kind='exact', number_text='1')


class StructuredStorageTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.patient = Patient.objects.create(full_name='Synthetic', date_of_birth=date(1990, 1, 1))
        cls.lab = LabTest.objects.create(code='SR72', name='Synthetic storage')
        cls.actor = get_user_model().objects.create_superuser(username='storage', password=None)

    def row(self, **fields):
        values = dict(patient=self.patient, lab_test=self.lab, test_date=date(2020, 1, 1),
                      result_kind='numeric', value='  1.00 ')
        return LabResult(**{**values, **fields})

    def round_trip(self, row):
        row.full_clean()
        expected = snapshot(row)
        row.save()
        row.refresh_from_db()
        self.assertEqual(snapshot(row), {**expected, 'id': row.pk})
        return row

    def test_exact_precision_and_all_shapes(self):
        maximum = '-' + '9' * 38 + '.' + '1' * 38
        for shape, classification, raw, payload in [
            ('exact', 'numeric', maximum, dict(number_text=maximum)),
            ('exact', 'numeric', '0.00', dict(number_text='0')),
            ('bound', 'numeric', ' <0.010 ', dict(number_text='0.01', comparison_operator='lt')),
            ('range', 'numeric', '2-10', dict(lower_text='2', upper_text='10')),
            ('range', 'numeric', '2-2', dict(lower_text='2', upper_text='2')),
            ('qualitative', 'qualitative', 'Negative', dict(result_code='negative')),
            ('ordinal', 'qualitative', '2+', dict(result_code='grade_2')),
            ('unavailable', 'numeric', 'Pending', dict(result_code='pending')),
            ('text', 'text', ' ۱۲.۳۰ ', {}),
        ]:
            with self.subTest(shape=shape, raw=raw):
                self.round_trip(self.row(value=raw, result_kind=classification, parser_version=1,
                                         rule_set_key='demo:1', parse_status='parsed',
                                         structured_kind=shape, **payload))

    def test_non_success_pairs(self):
        for status, reasons in REASONS.items():
            for reason in reasons:
                with self.subTest(status=status, reason=reason):
                    self.round_trip(self.row(**PROVENANCE, parse_status=status, parse_reason=reason))

    def test_model_rejects_noncanonical_numbers_before_coercion(self):
        for bad in (1.5, 1, True, '+1', '01', '1.', '.1', '1.0', '-0', '1e3', 'NaN', 'Inf',
                    ' 1', '۱', '1\n', '9' * 39, '0.' + '0' * 38 + '1'):
            with self.subTest(value=bad), self.assertRaises(ValidationError):
                self.row(**{**EXACT, 'number_text': bad}).full_clean()

    def test_model_semantics(self):
        interval = dict(structured_kind='range', rule_set_key='demo:1', number_text=None,
                        lower_text='10', upper_text='2')
        for invalid in [interval, {**interval, 'lower_text': '-1'}, dict(parser_version=True),
                        dict(rule_set_key='unversioned'), dict(rule_set_key='demo:0'),
                        dict(result_kind='qualitative'), dict(result_kind=''),
                        dict(structured_kind='ordinal', number_text=None, result_code='a b',
                             result_kind='qualitative', rule_set_key='demo:1')]:
            with self.subTest(invalid=invalid), self.assertRaises(ValidationError):
                self.row(**{**EXACT, **invalid}).full_clean()

    def test_database_rejects_invalid_states_even_without_full_clean(self):
        row = self.round_trip(self.row())
        rejected = dict(**PROVENANCE, parse_status='ambiguous', parse_reason='context_required')
        bad = [dict(number_text='1'), dict(parser_version=1), rejected | {'parse_reason': 'syntax'},
               rejected | {'parse_reason': None}, rejected | {'number_text': '1'},
               rejected | {'parse_status': 'unknown'}, rejected | {'structured_kind': 'text'}]
        bad.extend({**EXACT, key: None} for key in EXACT)
        bad.extend(EXACT | changes for changes in [
            dict(parser_version=2), dict(rule_set_key=''), dict(number_text=''),
            dict(structured_kind='unknown'), dict(result_code='unexpected'),
            dict(structured_kind='bound'), dict(structured_kind='bound', comparison_operator='eq'),
            dict(structured_kind='range', number_text=None, lower_text='1'),
            dict(structured_kind='qualitative', number_text=None), dict(parse_reason='syntax'),
        ])
        for invalid in bad:
            with self.subTest(invalid=invalid), self.assertRaises(IntegrityError), transaction.atomic():
                LabResult.objects.filter(pk=row.pk).update(**invalid)

    def test_audited_create_and_source_correction_derive_structure(self):
        self.assertFalse(set(FIELDS).intersection(LabResultForm.base_fields))
        row = create_record(self.row(), self.actor)
        self.assertEqual(row.value, '  1.00 ')
        self.assertEqual(RecordAudit.objects.get().after, snapshot(row))
        self.assertEqual(row.number_text, '1')
        row = correct_record(LabResult, row.pk, 0, {'value': ' ۱۲.۳۰ '}, 'Synthetic', self.actor)
        row.refresh_from_db()
        self.assertEqual(row.value, ' ۱۲.۳۰ ')
        self.assertEqual(row.number_text, '12.3')
        event = RecordAudit.objects.get(revision=1)
        self.assertEqual(event.before['number_text'], '1')
        self.assertEqual(event.after, snapshot(row))

    def test_create_cannot_supply_payload(self):
        with self.assertRaises(ValidationError):
            create_record(self.row(**EXACT), self.actor)
        self.assertFalse(LabResult.objects.exists())
        self.assertFalse(RecordAudit.objects.exists())

    def test_invalid_correction_rolls_back_and_void_preserves_payload(self):
        row = self.round_trip(self.row(**EXACT))
        for changes in ({'value': '  '}, {'result_kind': 'invalid'}, {'number_text': '2'}):
            with self.assertRaises(ValidationError):
                correct_record(LabResult, row.pk, 0, changes, 'Synthetic', self.actor)
        row.refresh_from_db()
        self.assertEqual((row.revision, row.value), (0, '  1.00 '))
        self.assertFalse(RecordAudit.objects.exists())
        correct_record(LabResult, row.pk, 0, {'notes': 'Review'}, 'Synthetic', self.actor)
        void_result(actor=self.actor, patient_pk=self.patient.pk, result_pk=row.pk,
                    revision=1, reason='Synthetic')
        self.assertEqual(RecordAudit.objects.count(), 2)
        for event in RecordAudit.objects.all():
            for data in (event.before, event.after):
                self.assertEqual({key: data[key] for key in FIELDS}, {**dict.fromkeys(FIELDS), **EXACT})
