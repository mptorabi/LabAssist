"""Synthetic 7A.1 A01–A24 cases; demo rules are not production profiles."""
from dataclasses import FrozenInstanceError, replace
from datetime import date
from decimal import localcontext

from django.core.exceptions import ValidationError
from django.test import SimpleTestCase, TestCase

from patients.models import Patient
from .models import LabResult, LabTest
from .structured_parser import RuleSet, derive, verify_structure
from .structured_schema_v1 import FIELDS


N, Q = 'numeric', 'qualitative'
RANGES = RuleSet('demo-range:1', 7, frozenset(('exact', 'bound', 'range')))
CATEGORIES = RuleSet('demo-category:1', 7, frozenset(('qualitative', 'ordinal', 'unavailable')), (
    ('Negative', 'qualitative', 'negative'), ('Not detected', 'qualitative', 'not_detected'),
    ('1', 'qualitative', 'code_one'), ('Trace', 'ordinal', 'trace'), ('2+', 'ordinal', 'grade_2'),
    ('Pending', 'unavailable', 'pending'), ('Not performed', 'unavailable', 'not_performed'),
))
COMPOSITE = RuleSet('demo-composite:1', 7, frozenset(), composites=frozenset(('A:1/B:2',)))
MAXIMUM = '-' + '9' * 38 + '.' + '9' * 38


class ParserTests(SimpleTestCase):
    def check_case(self, raw, kind, rules, status='parsed', reason=None, **payload):
        result = derive(raw, kind, 7, rules, 1)
        self.assertEqual((result.value, result.result_kind, result.lab_test_id), (raw, kind, 7))
        expected = dict.fromkeys(FIELDS)
        expected.update(parser_version=1, rule_set_key=rules.key if rules else 'base:1',
                        parse_status=status, parse_reason=reason, **payload)
        self.assertEqual(result.storage_fields(), expected)
        self.assertEqual(result, verify_structure(raw, kind, 7, expected, rules))

    def test_a01_to_a14(self):
        for raw, kind, rules, shape, data in [
            ('12.50', N, None, 'exact', dict(number_text='12.5')),
            ('<0.01', N, None, 'bound', dict(comparison_operator='lt', number_text='0.01')),
            ('>=200', N, None, 'bound', dict(comparison_operator='ge', number_text='200')),
            ('Negative', Q, CATEGORIES, 'qualitative', dict(result_code='negative')),
            ('Trace', Q, CATEGORIES, 'ordinal', dict(result_code='trace')),
            ('2+', Q, CATEGORIES, 'ordinal', dict(result_code='grade_2')),
            ('3-5', N, RANGES, 'range', dict(lower_text='3', upper_text='5')),
            ('Not detected', Q, CATEGORIES, 'qualitative', dict(result_code='not_detected')),
            ('Pending', N, CATEGORIES, 'unavailable', dict(result_code='pending')),
            ('Not performed', Q, CATEGORIES, 'unavailable', dict(result_code='not_performed')),
            ('1', Q, CATEGORIES, 'qualitative', dict(result_code='code_one')),
            ('12.50', 'text', None, 'text', {}),
            ('  ≤ ۰۰۵.۲۰  ', N, None, 'bound', dict(comparison_operator='le', number_text='5.2')),
            ('-0.00', N, None, 'exact', dict(number_text='0')),
        ]:
            with self.subTest(raw=raw, kind=kind):
                self.check_case(raw, kind, rules, structured_kind=shape, **data)

    def test_a15_to_a22_and_malformed_numbers(self):
        for raw, kind in [('3-5', N), ('Trace', Q), ('2+', Q), ('12', ''), ('۳+++', N), ('نامعلوم', Q)]:
            self.check_case(raw, kind, None, 'ambiguous', 'context_required')
        self.check_case('12', Q, None, 'conflict', 'classification_mismatch')
        self.check_case('5-3', N, RANGES, 'unsupported', 'reversed_range')
        self.check_case('A:1/B:2', Q, COMPOSITE, 'unsupported', 'composite')
        for raw in ('1e3', '1,5', '12 mg', '.5', '5.', 'NaN', '-inf', '+INFINITY', '1\n2',
                    '1 - -2', '-1-2', '١٫٢', '３', '<\t2', '1\u00a02', '−2', '12/3'):
            with self.subTest(raw=raw):
                self.check_case(raw, N, None, 'unsupported', 'syntax')
        self.check_case('0.' + '0' * 38 + '1', N, None, 'unsupported', 'precision_limit')
        for raw in ('0.' + '0' * 38 + '1', '1' * 39, '<' + '1' * 39, '9' * 39 + '-2'):
            self.check_case(raw, N, RANGES, 'unsupported', 'precision_limit')

    def test_a23_and_decimal_context(self):
        with localcontext() as context:
            context.prec = 2
            self.check_case(MAXIMUM, N, None, structured_kind='exact', number_text=MAXIMUM)
            for raw in ('0' * 254 + '1', '+01.' + '0' * 100):
                self.check_case(raw, N, None, structured_kind='exact', number_text='1')
            self.check_case('>  -٠٠٣.٤٠', N, None, structured_kind='bound',
                            comparison_operator='gt', number_text='-3.4')
            self.check_case('≥ +٠٢', N, None, structured_kind='bound',
                            comparison_operator='ge', number_text='2')
            for raw, upper in [('02.00 - 2', '2'), ('2-10', '10')]:
                self.check_case(raw, N, RANGES, structured_kind='range', lower_text='2', upper_text=upper)

    def test_a24_and_invalid_sources(self):
        for raw in (None, '', ' \t\n', 'x' * 256, 3, '2\x00'):
            with self.assertRaises(ValueError):
                derive(raw, N, 7)
        for args in [('1', 'structured', 7), ('1', N, True), ('1', N, 0), ('1', N, 8, RANGES),
                     ('1', N, 7, 'unknown:1'), ('1', N, 7, None, 2), ('1', N, 7, None, True)]:
            with self.assertRaises(ValueError):
                derive(*args)

    def test_filter_order_and_multiple_matches(self):
        rules = RuleSet('collision:1', 7, frozenset(('exact', 'qualitative', 'ordinal')),
                        (('1', 'qualitative', 'one'), ('1', 'ordinal', 'first')))
        self.check_case('1', Q, rules, 'ambiguous', 'multiple_matches')
        self.check_case('1', N, rules, structured_kind='exact', number_text='1')
        self.check_case('<2', Q, rules, 'conflict', 'profile_mismatch')
        self.check_case('1', N, CATEGORIES, 'conflict', 'classification_mismatch')
        self.check_case('A:1/B:2', 'text', COMPOSITE, structured_kind='text')
        self.check_case('A:1/B:2', '', COMPOSITE, 'ambiguous', 'context_required')
        for raw in ('negative', 'Not  detected'):
            self.check_case(raw, Q, CATEGORIES, 'ambiguous', 'context_required')

    def test_profile_integrity_and_immutability(self):
        for change in [dict(key='base:1'), dict(key='bad:0'), dict(key='x' * 99 + ':1'),
                       dict(shapes={'exact'}), dict(shapes=frozenset(('unknown',))),
                       dict(tokens=[]), dict(tokens=CATEGORIES.tokens * 2), dict(lab_test_id=False),
                       dict(composites=frozenset((' 1',))), dict(tokens=(('X', 'ordinal', 'a b'),)),
                       dict(tokens=(('۱', 'ordinal', 'one'),)), dict(tokens=(('X', 'exact', 'x'),))]:
            with self.assertRaises(ValueError):
                replace(CATEGORIES, **change)
        with self.assertRaises(FrozenInstanceError):
            RANGES.key = 'changed:1'
        result = derive('1', N, 7)
        with self.assertRaises(FrozenInstanceError):
            result.value = '2'
        with self.assertRaises(ValidationError):
            replace(result, comparison_operator='lt')

    def test_snapshot_rejects_tampering_and_missing_nulls(self):
        result = derive('Trace', Q, 7, CATEGORIES)
        original = result.storage_fields()
        for change in [dict(result_code='other'), dict(value='Trace'), dict(parser_version=True),
                       dict(rule_set_key='demo-category:2'), dict(number_text='0')]:
            with self.assertRaises(ValueError):
                verify_structure('Trace', Q, 7, original | change, CATEGORIES)
        original.pop('lower_text')
        with self.assertRaises(ValueError):
            verify_structure('Trace', Q, 7, original, CATEGORIES)
        self.assertIn('lower_text', result.storage_fields())


class ParserStorageTests(TestCase):
    def test_a23_synthetic_round_trip_only(self):
        patient = Patient.objects.create(full_name='Synthetic', date_of_birth=date(1990, 1, 1))
        lab = LabTest.objects.create(code='SR73', name='Synthetic parser')
        with self.assertNumQueries(0):
            result = derive(MAXIMUM, N, lab.pk)
        row = LabResult(patient=patient, lab_test=lab, test_date=date(2020, 1, 1),
                        value=result.value, result_kind=N, **result.storage_fields())
        row.full_clean()
        row.save()
        row.refresh_from_db()
        self.assertEqual((row.value, row.number_text), (MAXIMUM, MAXIMUM))
        self.assertEqual({k: getattr(row, k) for k in FIELDS}, result.storage_fields())
        ordinary = LabResult.objects.create(patient=patient, lab_test=lab, test_date=row.test_date,
                                            value='12.50', result_kind=N)
        ordinary.refresh_from_db()
        self.assertTrue(all(getattr(ordinary, name) is None for name in FIELDS))
