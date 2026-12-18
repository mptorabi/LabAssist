"""Synthetic web entry regressions for Phase 6C.3."""
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from core.models import RecordAudit
from . import test_report_workflow as workflow
from .models import LabReport, LabResult, SubmissionReceipt
from .submissions import issue_token


class SubmissionTests(TestCase):
    setUp = workflow.ReportWorkflowTests.setUp
    payload = workflow.ReportWorkflowTests.payload

    def counts(self):
        return tuple(model.objects.count() for model in (
            SubmissionReceipt, LabReport, LabResult, RecordAudit,
        ))

    def single(self):
        url = reverse('labs:result_create', args=[self.patient.pk])
        response = self.client.get(url)
        self.assertContains(response, 'name="submission_token"')
        return url, dict(submission_token=response.context['submission_token'],
                         lab_test=self.a.pk, test_date=self.day.isoformat(), value='14')

    def test_single_invalid_then_retry_then_replay(self):
        url, data = self.single()
        response = self.client.post(url, dict(data, value=''))
        self.assertEqual(response.context['submission_token'], data['submission_token'])
        self.assertEqual(self.counts(), (0, 0, 0, 0))
        self.assertEqual(self.client.post(url, data).status_code, 302)
        self.assertEqual(self.client.post(url, data).status_code, 409)
        self.assertEqual(self.client.post(url, dict(data, value='15')).status_code, 409)
        self.assertEqual(self.counts(), (1, 0, 1, 1))
        self.assertEqual(LabResult.objects.get().value, '14')

    def test_independent_single_forms_allow_identical_values(self):
        url, first = self.single()
        _, second = self.single()
        self.assertNotEqual(first['submission_token'], second['submission_token'])
        for data in (first, second):
            self.assertEqual(self.client.post(url, data).status_code, 302)
        self.assertEqual(self.counts(), (2, 0, 2, 2))

    def test_invalid_tokens_fail_closed(self):
        url, data = self.single()
        token = data.pop('submission_token')
        self.assertEqual(self.client.post(url, data).status_code, 409)
        other = get_user_model().objects.create_user(username='synthetic-second')
        for invalid in ('', token + 'x', [token, token],
                        issue_token(self.user, self.other, 'result'),
                        issue_token(other, self.patient, 'result'),
                        issue_token(self.user, self.patient, 'report')):
            response = self.client.post(url, dict(data, submission_token=invalid))
            self.assertEqual(response.status_code, 409)
        self.assertEqual(self.counts(), (0, 0, 0, 0))

    def test_expired_report(self):
        with patch('django.core.signing.time.time', return_value=1):
            data = self.payload()
        self.assertEqual(self.client.post(self.url, data).status_code, 409)
        self.assertEqual(self.counts(), (0, 0, 0, 0))

    def test_report_round_trip_and_replay(self):
        start = self.client.get(self.url)
        token = start.context['submission_token']
        data = dict(self.payload(), submission_token=token)
        data['results-1-value'] = 'Negative'
        for action in ('remove_blank', 'review', 'edit', 'review'):
            response = self.client.post(self.url, dict(data, action=action))
            self.assertContains(response, f'name="submission_token" value="{token}"')
        self.assertEqual(self.counts(), (0, 0, 0, 0))
        self.assertEqual(self.client.post(self.url, data).status_code, 302)
        self.assertEqual(self.client.post(self.url, data).status_code, 409)
        self.assertEqual(self.counts(), (1, 1, 2, 3))

    def test_failed_write_does_not_consume_receipt(self):
        data = self.payload()
        with patch.object(LabResult, 'save', side_effect=RuntimeError('synthetic failure')):
            with self.assertRaises(RuntimeError):
                self.client.post(self.url, data)
        self.assertEqual(self.counts(), (0, 0, 0, 0))
        self.assertEqual(self.client.post(self.url, data).status_code, 302)

    def test_match_appearing_after_review_requires_confirmation(self):
        data = self.payload('review')
        self.assertFalse(self.client.post(self.url, data).context['similar_warning'])
        LabReport.objects.create(patient=self.patient, report_number=' syn-001 ')
        data.update(action='save', confirm_similar='yes', review_proof='forged')
        response = self.client.post(self.url, data)
        self.assertContains(response, 'name="confirm_similar"')
        proof = response.context['review_proof']
        data.update(review_proof=proof)
        for changes in ({'confirm_similar': ''}, {'results-0-value': 'changed'},
                        {'notes': 'changed'}, {'submission_token': self.payload()['submission_token']}):
            self.assertContains(self.client.post(self.url, {**data, **changes}), 'A similar report')
        self.assertEqual(self.counts(), (0, 1, 0, 0))
        self.assertEqual(self.client.post(self.url, data).status_code, 302)
        self.assertEqual(self.client.post(self.url, data).status_code, 409)
        self.assertEqual(self.counts(), (1, 2, 1, 2))

    def test_match_set_change_requires_new_confirmation(self):
        LabReport.objects.create(patient=self.patient, report_number='SYN-001')
        data = self.payload('review')
        proof = self.client.post(self.url, data).context['review_proof']
        LabReport.objects.create(patient=self.patient, report_number='SYN-001')
        data.update(action='save', confirm_similar='yes', review_proof=proof)
        response = self.client.post(self.url, data)
        self.assertNotEqual(response.context['review_proof'], proof)
        self.assertEqual(self.counts(), (0, 2, 0, 0))

    def test_patient_scope_and_lab_date(self):
        data = dict(self.payload('review'), report_date=self.day.isoformat())
        LabReport.objects.create(patient=self.other, report_number='SYN-001')
        self.assertFalse(self.client.post(self.url, data).context['similar_warning'])
        LabReport.objects.create(patient=self.patient, report_date=self.day,
                                 laboratory_name='synthetic   LABORATORY')
        self.assertContains(self.client.post(self.url, data), 'A similar report')

    def test_sparse_header_requires_all_rows(self):
        data = dict(self.payload(), report_number='', laboratory_name='')
        data['results-1-value'] = 'Negative'
        self.assertEqual(self.client.post(self.url, data).status_code, 302)
        data.update(action='review', submission_token=self.payload()['submission_token'])
        self.assertContains(self.client.post(self.url, data), 'A similar report')
        data['results-1-value'] = ''
        self.assertFalse(self.client.post(self.url, data).context['similar_warning'])

    def test_no_report_read_permission_always_gets_generic_prompt(self):
        self.user.user_permissions.remove(self.user.user_permissions.get(codename='view_labreport'))
        data = self.payload('review')
        before = self.client.post(self.url, data)
        LabReport.objects.create(patient=self.patient, report_number='SYN-001')
        after = self.client.post(self.url, data)
        for response in (before, after):
            self.assertContains(response, 'authorized reviewer')
            self.assertNotContains(response, 'A similar report')
        self.assertEqual(before.context['review_proof'], after.context['review_proof'])
