"""Synthetic Phase 7A.5 integration cases. No patient fixtures or external rules."""
from unittest.mock import patch

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from core.audit import StaleRecord, correct_record, create_record, snapshot
from core.models import RecordAudit
from . import test_structured_storage as storage, test_submissions as submissions
from .models import LabResult
from .structured_schema_v1 import PAYLOAD
from .structured_storage import unprocessed


class PersistenceTests(TestCase):
    setUpTestData = classmethod(storage.StructuredStorageTests.setUpTestData.__func__)
    row = storage.StructuredStorageTests.row

    def change(self, row, **changes):
        return correct_record(LabResult, row.pk, row.revision, changes, 'Synthetic correction', self.actor)

    def test_bound_to_exact_to_conflict_to_ambiguous(self):
        row = create_record(self.row(value='  ≤۱۲.۵۰  '), self.actor)
        self.assertEqual((row.number_text, row.comparison_operator), ('12.5', 'le'))
        row = self.change(row, value=' ۱۲.۵۰ ')
        self.assertEqual((row.structured_kind, row.comparison_operator), ('exact', None))
        for classification, status in [('qualitative', 'conflict'), ('', 'ambiguous')]:
            row = self.change(row, result_kind=classification)
            row.refresh_from_db()
            self.assertEqual(row.value, ' ۱۲.۵۰ ')
            self.assertEqual(row.parse_status, status)
            self.assertIsNone(row.structured_kind)
            self.assertTrue(all(getattr(row, key) is None for key in PAYLOAD))
            self.assertEqual(RecordAudit.objects.get(revision=row.revision).after, snapshot(row))

    def test_legacy_metadata_only_then_source_edit(self):
        row = self.row()
        row.save()
        with patch('core.audit.derive', side_effect=AssertionError('Unexpected reprocessing')):
            row = self.change(row, notes='Metadata only', value=row.value)
        self.assertTrue(unprocessed(row))
        row = self.change(row, value='2,1')
        event = RecordAudit.objects.get(revision=2)
        self.assertNotIn('parse_status', event.before)
        self.assertEqual(row.parse_status, 'unsupported')
        self.assertEqual(event.after, snapshot(row))

    def test_classification_change_via_model_form(self):
        row = create_record(self.row(), self.actor)
        self.client.force_login(self.actor)
        url = reverse('labs:result_corrections', args=[self.patient.pk, row.pk])
        response = self.client.post(url, dict(test_date=row.test_date.isoformat(), value=row.value,
            result_kind='text', revision=0, reason='Source says text', number_text='999'))
        self.assertEqual(response.status_code, 302)
        row.refresh_from_db()
        self.assertEqual((row.value, row.structured_kind, row.number_text), ('  1.00 ', 'text', None))

    def test_stale_or_failed_correction_cannot_change_structure(self):
        old = create_record(self.row(), self.actor)
        row = self.change(old, value='<5')
        before = snapshot(row)
        with self.assertRaises(StaleRecord):
            self.change(old, value='30')
        with patch('core.audit.log', side_effect=RuntimeError), self.assertRaises(RuntimeError):
            self.change(row, value='30')
        with patch('core.audit.derive') as fake, self.assertRaises(ValidationError):
            fake.return_value.storage_fields.return_value = {'number_text': '999'}
            self.change(row, value='30')
        row.refresh_from_db()
        self.assertEqual((row.revision, snapshot(row), RecordAudit.objects.count()), (1, before, 2))


class ReviewTests(TestCase):
    setUp = submissions.SubmissionTests.setUp
    payload = submissions.SubmissionTests.payload
    counts = submissions.SubmissionTests.counts
    single = submissions.SubmissionTests.single

    def test_single_missing_duplicate_and_stale_proofs_then_retry(self):
        url, data = self.single()
        data.update(result_kind='numeric')
        review = self.client.post(url, dict(data, action='preview'))
        proof = review.context['review_proof']
        self.assertTrue(proof)
        data.update(action='confirm', value='  <5 ')
        for extra in ({}, {'review_proof': proof}, {'review_proof': [proof, proof]}):
            response = self.client.post(url, {**data, **extra})
            self.assertContains(response, 'confirm again')
            self.assertEqual(self.counts(), (0, 0, 0, 0))
        data.update(review_proof=response.context['review_proof'])
        self.assertEqual(self.client.post(url, data).status_code, 302)
        self.assertEqual(self.client.post(url, data).status_code, 409)
        self.assertEqual(self.counts(), (1, 0, 1, 1))
        self.assertEqual(LabResult.objects.get().number_text, '5')

    def test_no_match_report_rejects_previous_rule_version(self):
        data = self.payload('review')
        data['results-0-result_kind'] = 'numeric'
        with patch('labs.submissions.derive') as previous:
            previous.return_value.storage_fields.return_value = {'rule_set_key': 'previous:1'}
            old = self.client.post(self.url, data).context['review_proof']
        data.update(action='confirm', review_proof=old)
        response = self.client.post(self.url, data)
        self.assertTrue(response.context['reviewing'])
        self.assertNotEqual(response.context['review_proof'], old)
        self.assertEqual(self.counts(), (0, 0, 0, 0))
        data.update(review_proof=response.context['review_proof'])
        self.assertEqual(self.client.post(self.url, data).status_code, 302)
        self.assertEqual(LabResult.objects.get().rule_set_key, 'base:1')

    def test_second_row_failure_rolls_back_everything_and_allows_retry(self):
        data = self.payload()
        data.update({'results-0-result_kind': 'numeric', 'results-1-value': '  >۸ ',
                     'results-1-result_kind': 'numeric'})
        from .structured_parser import derive

        def interrupt(value, *args):
            if value == '  >۸ ':
                raise RuntimeError('Synthetic parser interruption')
            return derive(value, *args)

        with patch('core.audit.derive', side_effect=interrupt), self.assertRaises(RuntimeError):
            self.client.post(self.url, data)
        self.assertEqual(self.counts(), (0, 0, 0, 0))
        self.assertEqual(self.client.post(self.url, data).status_code, 302)
        self.assertEqual(self.counts(), (1, 1, 2, 3))
        self.assertEqual(LabResult.objects.get(lab_test=self.a).number_text, '12.5')
        self.assertEqual(LabResult.objects.get(lab_test=self.b).comparison_operator, 'gt')
