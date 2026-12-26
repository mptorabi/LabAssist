"""Synthetic storage inventory and unsplit parent lifecycle regressions."""
import json
from io import StringIO
from unittest.mock import patch

from django.core.management import call_command
from django.test import TestCase

from core.audit import StaleRecord, correct_record, create_record
from core.models import RecordAudit
from . import test_structured_storage as storage
from .result_structure_inventory import storage_state
from .models import LabResult
from .structured_parser import RuleSet, derive
from .structured_schema_v1 import PAYLOAD, REASONS
from .structured_storage import unprocessed
from .voiding import void_result


class LegacyReviewTests(TestCase):
    setUpTestData = classmethod(storage.StructuredStorageTests.setUpTestData.__func__)
    row = storage.StructuredStorageTests.row

    def inventory(self, *args):
        output = StringIO()
        call_command('summarize_result_structure', *args, stdout=output)
        return json.loads(output.getvalue())

    def retire(self, row):
        return void_result(actor=self.actor, patient_pk=self.patient.pk, result_pk=row.pk,
                           revision=row.revision, reason='Synthetic retirement')

    def test_empty_database_has_fixed_zero_buckets(self):
        empty = dict(total=0, unprocessed=0, parsed=0, ambiguous=0, unsupported=0,
                     conflict=0, invalid=0, unclassified=0, declared_composite=0)
        self.assertEqual(self.inventory(), {'active': empty, 'voided': empty})

    def test_reason_buckets_reconcile_and_do_not_change_the_default_report(self):
        for status, reasons in REASONS.items():
            for reason in reasons:
                self.row(**storage.PROVENANCE, parse_status=status, parse_reason=reason).save()
        self.row(**{**storage.EXACT, 'number_text': '01'}).save()
        basic = self.inventory()
        with self.assertNumQueries(1):
            detailed = self.inventory('--by-reason')
        for name, group in detailed.items():
            reasons = group.pop('reasons')
            self.assertEqual(group, basic[name])
            self.assertEqual(set(reasons), set(REASONS))
            for status, keys in REASONS.items():
                self.assertEqual(reasons[status], dict.fromkeys(keys, int(name == 'active')))
                self.assertEqual(sum(reasons[status].values()), group[status])
            self.assertEqual(reasons['unsupported']['composite'], group['declared_composite'])

    def test_voided_reason_is_separate_from_active_reasons(self):
        row = create_record(self.row(value='1/2'), self.actor)
        self.retire(row)
        groups = self.inventory('--by-reason')
        self.assertEqual(groups['active']['reasons']['unsupported']['syntax'], 0)
        self.assertEqual(groups['voided']['reasons']['unsupported']['syntax'], 1)

    def test_classification_and_storage_are_independent(self):
        self.row(result_kind='').save()
        self.row().save()
        for kind, value in [('numeric', '1'), ('', '2'), ('qualitative', '3'),
                            ('numeric', '4,5'), ('text', 'A:1; A:2')]:
            create_record(self.row(result_kind=kind, value=value), self.actor)
        self.assertEqual(self.inventory()['active'], dict(
            total=7, unprocessed=2, parsed=2, ambiguous=1, unsupported=1,
            conflict=1, invalid=0, unclassified=2, declared_composite=0))

    def test_invalid_storage_is_never_counted_as_legacy_or_success(self):
        self.assertEqual(storage_state(self.row(parser_version=1)), 'invalid')
        self.assertEqual(storage_state(self.row(**{**storage.EXACT, 'parser_version': 2})), 'invalid')
        self.row(**{**storage.EXACT, 'number_text': '01'}).save()
        self.row(**storage.EXACT).save()
        group = self.inventory()['active']
        self.assertEqual((group['invalid'], group['unprocessed'], group['parsed']), (1, 0, 1))

    def test_only_explicit_composite_reason_counts(self):
        raw = '1/2'
        profile = RuleSet('demo:1', self.lab.pk, frozenset(), composites=frozenset({raw}))
        fields = derive(raw, 'numeric', self.lab.pk, profile).storage_fields()
        self.assertTrue(all(fields[name] is None for name in PAYLOAD))
        self.row(value=raw, **fields).save()
        self.row(value=raw).save()
        create_record(self.row(value=raw), self.actor)
        group = self.inventory()['active']
        self.assertEqual((group['total'], group['unsupported'], group['declared_composite']), (3, 2, 1))

    def test_inventory_is_one_read_without_identity_or_transcription_columns(self):
        self.row(value='PRIVATE_VALUE', notes='PRIVATE_NOTE', unit='PRIVATE_UNIT').save()
        create_record(self.row(value='1234567'), self.actor)
        before = list(LabResult.objects.order_by('pk').values())
        events = list(RecordAudit.objects.order_by('pk').values())
        with patch('labs.structured_parser.derive', side_effect=AssertionError), self.assertNumQueries(1) as queries:
            first = self.inventory()
        sql = queries.captured_queries[0]['sql'].lower()
        self.assertTrue(sql.startswith('select'))
        for name in ('patient_id', 'report_id', 'lab_test_id', 'value', 'notes', 'unit', 'id'):
            self.assertNotIn(f'"{name}"', sql)
        self.assertTrue(all(type(n) is int for group in first.values() for n in group.values()))
        self.assertEqual(first, self.inventory())
        self.assertEqual(before, list(LabResult.objects.order_by('pk').values()))
        self.assertEqual(events, list(RecordAudit.objects.order_by('pk').values()))

    def test_legacy_metadata_then_source_correction_moves_only_one_row(self):
        row = self.row(value='A:1; A:2', result_kind='')
        row.save()
        initial = self.inventory()
        row = correct_record(LabResult, row.pk, row.revision, {'notes': 'Synthetic'},
                             'Metadata only', self.actor)
        self.assertEqual(initial, self.inventory())
        row = correct_record(LabResult, row.pk, row.revision, {'result_kind': 'text'},
                             'Source classification', self.actor)
        self.assertEqual(row.value, 'A:1; A:2')
        group = self.inventory()['active']
        self.assertEqual((group['total'], group['unprocessed'], group['parsed'], group['unclassified']),
                         (1, 0, 1, 0))

    def test_voided_legacy_stays_unprocessed_and_separate(self):
        row = self.row(value='  A:1; A:2  ')
        row.save()
        self.retire(row)
        result = self.inventory()
        self.assertEqual((result['active']['total'], result['voided']['unprocessed']), (0, 1))
        row.refresh_from_db()
        self.assertTrue(unprocessed(row))
        self.assertEqual(row.value, '  A:1; A:2  ')

    def test_repeated_keys_follow_one_parent_through_correction_and_void(self):
        raw = '  A:1; A:2  '
        row = create_record(self.row(value=raw, result_kind='text'), self.actor)
        corrected = '  A:2; A:1  '
        row = correct_record(LabResult, row.pk, row.revision, {'value': corrected},
                             'Synthetic reorder', self.actor)
        event = RecordAudit.objects.get(revision=row.revision)
        self.assertEqual((event.before['value'], event.after['value']), (raw, corrected))
        retired = self.retire(row)
        with self.assertRaises(StaleRecord):
            correct_record(LabResult, row.pk, retired.revision, {'value': raw}, 'Retry', self.actor)
        self.assertEqual(LabResult.objects.count(), 1)
        self.assertEqual((retired.value, retired.structured_kind), (corrected, 'text'))
        self.assertEqual(self.inventory()['voided']['parsed'], 1)
