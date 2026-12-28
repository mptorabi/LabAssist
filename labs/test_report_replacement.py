"""Synthetic web regressions for the complete-report replacement path."""
from unittest.mock import patch

from django.contrib.auth.models import Permission
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import Client, TestCase
from django.urls import reverse

from core.audit import StaleRecord, correct_record
from core.models import RecordAudit
from . import test_report_workflow as workflow
from .models import LabReport, LabResult, SubmissionReceipt
from .result_structure_inventory import summarize_result_structure
from .voiding import void_result


class ReplacementTests(TestCase):
    payload = workflow.ReportWorkflowTests.payload

    def setUp(self):
        workflow.ReportWorkflowTests.setUp(self)
        self.user.user_permissions.add(*Permission.objects.filter(
            content_type__app_label='labs', codename__in=[
                'replace_labreport', 'void_labresult', 'change_labreport', 'change_labresult',
            ],
        ))
        self.original = LabReport.objects.create(patient=self.patient, report_number='SYN-001')
        self.row = self.add_row(self.a)
        self.replace = self.route('report_replace')
        self.detail = self.route('report_detail')

    def add_row(self, test):
        return LabResult.objects.create(patient=self.patient, report=self.original,
                                        lab_test=test, value='old', test_date=self.day)

    def route(self, name, report=None):
        return reverse('labs:' + name, args=[self.patient.pk, (report or self.original).pk])

    def reviewed(self, report=None):
        url = self.route('report_replace', report)
        token = self.client.get(url).context['submission_token']
        data = dict(self.payload('review'), submission_token=token)
        review = self.client.post(url, data)
        self.assertContains(review, 'Replace report permanently')
        self.assertTrue(review.context['review_proof'])
        return dict(data, action='save', review_proof=review.context['review_proof'],
                    confirm_replace='yes', reason='  Revised source document  ')

    def replace_once(self):
        response = self.client.post(self.replace, self.reviewed())
        self.assertEqual(response.status_code, 302)
        self.original.refresh_from_db()
        self.assertEqual(response.url, self.route('report_detail', self.original.replaced_by))
        return self.original.replaced_by

    def unchanged(self):
        self.original.refresh_from_db()
        self.row.refresh_from_db()
        self.assertIsNone(self.original.replaced_by_id)
        self.assertEqual(self.original.revision, 0)
        self.assertIsNone(self.row.voided_at)
        self.assertEqual(LabReport.objects.count(), 1)
        self.assertFalse(SubmissionReceipt.objects.exists())
        self.assertFalse(RecordAudit.objects.exists())

    def test_review_and_edit_do_not_write(self):
        data = self.reviewed()
        self.assertContains(self.client.post(self.replace, dict(data, action='edit')), 'Review results')
        self.unchanged()

    def test_authorization_and_csrf(self):
        data = self.reviewed()
        strict = Client(enforce_csrf_checks=True)
        strict.force_login(self.user)
        self.assertEqual(strict.post(self.replace, data).status_code, 403)
        self.assertEqual(self.client.delete(self.replace).status_code, 405)
        self.client.logout()
        self.assertEqual(self.client.get(self.replace).status_code, 302)
        self.unchanged()

    def test_each_required_permission(self):
        data = self.reviewed()
        for perm in list(self.user.user_permissions.exclude(codename__startswith='change_')):
            with self.subTest(permission=perm.codename):
                self.user.user_permissions.remove(perm)
                self.assertEqual(self.client.get(self.replace).status_code, 403)
                self.assertEqual(self.client.post(self.replace, data).status_code, 403)
                if perm.codename == 'replace_labreport':
                    self.assertNotContains(self.client.get(self.detail), 'Replace this report')
                self.user.user_permissions.add(perm)
        self.unchanged()

    def test_wrong_patient_or_mixed_ownership(self):
        wrong = reverse('labs:report_replace', args=[self.other.pk, self.original.pk])
        self.assertEqual(self.client.get(wrong).status_code, 404)
        LabResult.objects.filter(pk=self.row.pk).update(patient=self.other)
        self.assertEqual(self.client.get(self.replace).status_code, 409)
        self.unchanged()

    def test_confirmation_reason_and_review_are_required(self):
        data = self.reviewed()
        for changes in ({'reason': '   '}, {'reason': 'x' * 1001}, {'reason': ['a', 'b']},
                        {'confirm_replace': ''}, {'confirm_replace': ['yes', 'yes']},
                        {'review_proof': ''}, {'review_proof': 'forged'}, {'notes': 'changed'},
                        {'results-0-value': '42'}, {'results-0-value': ''}):
            with self.subTest(fields=list(changes)):
                self.assertEqual(self.client.post(self.replace, {**data, **changes}).status_code, 200)
                self.unchanged()

    def test_nonce_cannot_move_between_workflows_or_sources(self):
        data = self.reviewed()
        self.assertEqual(self.client.post(self.url, data).status_code, 409)
        normal = self.payload()['submission_token']
        self.assertEqual(self.client.post(self.replace, dict(data, submission_token=normal)).status_code, 409)
        other = LabReport.objects.create(patient=self.patient)
        self.assertEqual(self.client.post(self.route('report_replace', other), data).status_code, 409)
        self.assertFalse(SubmissionReceipt.objects.exists())

    def test_atomic_success_and_history(self):
        sibling = self.add_row(self.b)
        standalone = LabResult.objects.create(patient=self.patient, lab_test=self.a, value='alone', test_date=self.day)
        new = self.replace_once()
        self.assertEqual(new.replaces, self.original)
        self.assertEqual(new.created_by, self.user)
        self.assertEqual(new.results.active().get().value, ' 12.50 ')
        self.assertEqual(self.original.results.voided().count(), 2)
        self.assertEqual(set(LabResult.objects.active().values_list('pk', flat=True)),
                         {standalone.pk, new.results.get().pk})
        for old in (self.row, sibling):
            old.refresh_from_db()
            self.assertEqual((old.value, old.report_id, old.revision), ('old', self.original.pk, 1))
            self.assertTrue(RecordAudit.objects.filter(action='void', record_id=old.pk).exists())
        event = RecordAudit.objects.get(action='replace')
        self.assertEqual(event.record_id, self.original.pk)
        self.assertEqual(event.actor, self.user)
        self.assertEqual(event.reason, 'Revised source document')
        self.assertIsNone(event.before['replaced_by_id'])
        self.assertEqual(event.after['replaced_by_id'], new.pk)
        self.assertEqual(event.revision, 1)
        self.assertEqual(SubmissionReceipt.objects.count(), 1)

    def test_replacement_keeps_legacy_composite_as_one_retired_observation(self):
        raw = '  A:1; A:2  '
        self.row.value = raw
        self.row.save(update_fields=['value'])
        before = summarize_result_structure()
        self.assertEqual(before['active']['unprocessed'], 1)
        successor = self.replace_once()
        self.row.refresh_from_db()
        after = summarize_result_structure()
        self.assertEqual((self.row.value, self.row.report_id), (raw, self.original.pk))
        self.assertEqual((after['voided']['total'], after['voided']['unprocessed']), (1, 1))
        self.assertEqual((after['active']['total'], after['active']['unprocessed']), (1, 0))
        self.assertEqual(successor.results.get().value, ' 12.50 ')
        event = RecordAudit.objects.get(action='void', record_id=self.row.pk)
        self.assertEqual((event.before['value'], event.after['value']), (raw, raw))

    def test_successor_uses_own_structure_and_preserves_retired_bound(self):
        correct_record(LabResult, self.row.pk, 0, {'value': '<5', 'result_kind': 'numeric'},
                       'Synthetic correction', self.user)
        data = self.reviewed()
        data['results-0-result_kind'] = 'numeric'
        data['action'] = 'confirm'
        stale = self.client.post(self.replace, data)
        self.assertTrue(stale.context['reviewing'])
        self.assertFalse(SubmissionReceipt.objects.exists())
        data['review_proof'] = stale.context['review_proof']
        self.assertEqual(self.client.post(self.replace, data).status_code, 302)
        self.row.refresh_from_db()
        self.assertIsNotNone(self.row.voided_at)
        self.assertEqual((self.row.number_text, self.row.comparison_operator), ('5', 'lt'))
        event = RecordAudit.objects.get(action='void', record_id=self.row.pk)
        self.assertEqual(event.before['comparison_operator'], event.after['comparison_operator'])
        successor = LabResult.objects.active().get()
        self.assertEqual((successor.structured_kind, successor.number_text), ('exact', '12.5'))
        self.assertIsNone(successor.comparison_operator)

    def test_replacement_keeps_retired_unit_review_separate(self):
        old = correct_record(LabResult, self.row.pk, 0, {'unit': ' μmol/L '},
                             'Synthetic correction', self.user)
        data = self.reviewed()
        data.update({'results-0-unit': 'U', 'action': 'confirm'})
        stale = self.client.post(self.replace, data)
        self.assertTrue(stale.context['reviewing'])
        self.assertFalse(SubmissionReceipt.objects.exists())
        data['review_proof'] = stale.context['review_proof']
        self.assertEqual(self.client.post(self.replace, data).status_code, 302)
        self.row.refresh_from_db()
        self.assertIsNotNone(self.row.voided_at)
        self.assertEqual((self.row.unit, self.row.unit_review), (' μmol/L ', old.unit_review))
        event = RecordAudit.objects.get(action='void', record_id=self.row.pk)
        self.assertEqual(event.after['unit_review'], old.unit_review)
        successor = LabResult.objects.active().get()
        self.assertEqual((successor.unit, successor.reviewed_unit['status']), ('U', 'ambiguous'))
        self.assertIsNone(successor.reviewed_unit['key'])

    def test_existing_void_is_not_overwritten(self):
        void_result(actor=self.user, patient_pk=self.patient.pk, result_pk=self.row.pk,
                    revision=0, reason='Earlier reason')
        self.replace_once()
        self.row.refresh_from_db()
        self.assertEqual(self.row.revision, 1)
        self.assertEqual(RecordAudit.objects.get(action='void').reason, 'Earlier reason')

    def test_replay_and_competing_forms(self):
        first, second = self.reviewed(), self.reviewed()
        self.assertEqual(self.client.post(self.replace, first).status_code, 302)
        for data in (first, second):
            self.assertEqual(self.client.post(self.replace, data).status_code, 409)
        self.assertEqual(LabReport.objects.count(), 2)
        self.assertEqual(RecordAudit.objects.filter(action='replace').count(), 1)

    def test_stale_report_and_row(self):
        for record in (self.original, self.row):
            data = self.reviewed()
            correct_record(type(record), record.pk, 0, {'notes': 'Updated'}, 'Correction', self.user)
            self.assertEqual(self.client.post(self.replace, data).status_code, 409)
        self.assertFalse(SubmissionReceipt.objects.exists())

    def test_child_change_during_write_rolls_back(self):
        from . import report_views
        data = self.reviewed()
        original_retire = report_views.retire_source

        def intervene(**kwargs):
            self.add_row(self.b)
            original_retire(**kwargs)

        with patch('labs.report_views.retire_source', side_effect=intervene):
            self.assertEqual(self.client.post(self.replace, data).status_code, 409)
        self.unchanged()
        self.assertEqual(LabResult.objects.count(), 1)

    def test_new_match_requires_another_review(self):
        data = self.reviewed()
        LabReport.objects.create(patient=self.patient, report_number='SYN-001')
        response = self.client.post(self.replace, data)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['similar_warning'])
        self.assertNotEqual(response.context['review_proof'], data['review_proof'])
        self.assertFalse(SubmissionReceipt.objects.exists())
        self.assertFalse(RecordAudit.objects.exists())
        self.row.refresh_from_db()
        self.assertIsNone(self.row.voided_at)

    def test_failure_after_first_void_rolls_back_both_rows(self):
        sibling = self.add_row(self.b)
        data = self.reviewed()
        with patch('labs.replacement.void_result') as retire:
            # Run the first write normally before simulating a stale second row.
            def interrupted(**kwargs):
                if kwargs['result_pk'] == sibling.pk:
                    raise StaleRecord()
                return void_result(**kwargs)
            retire.side_effect = interrupted
            self.assertEqual(self.client.post(self.replace, data).status_code, 409)
            self.assertEqual(retire.call_count, 2)
        self.unchanged()
        self.assertEqual(self.original.results.active().count(), 2)

    def test_final_audit_failure_rolls_back_everything(self):
        data = self.reviewed()
        with patch('labs.replacement.log', side_effect=RuntimeError('Synthetic failure')):
            with self.assertRaises(RuntimeError):
                self.client.post(self.replace, data)
        self.unchanged()
        self.assertEqual(LabResult.objects.count(), 1)
        self.assertEqual(self.client.post(self.replace, data).status_code, 302)

    def test_archived_report_is_read_only(self):
        new = self.replace_once()
        old = self.client.get(self.detail)
        self.assertContains(old, 'REPLACED')
        self.assertContains(old, self.route('report_detail', new))
        self.assertNotContains(old, 'Download recorded-data PDF')
        self.assertContains(self.client.get(self.list_url), 'REPLACED')
        self.assertEqual(self.client.get(self.route('report_pdf')).status_code, 409)
        self.assertEqual(self.client.post(self.route('report_corrections'), {}).status_code, 409)
        with self.assertRaises(StaleRecord):
            correct_record(LabReport, self.original.pk, 1, {'notes': 'x'}, 'Change', self.user)
        with self.assertRaises(ValidationError):
            LabResult(patient=self.patient, report=self.original, lab_test=self.a,
                      test_date=self.day, value='x').full_clean()

    def test_chain_and_cycle_guard(self):
        middle = self.replace_once()
        url = self.route('report_replace', middle)
        self.assertEqual(self.client.post(url, self.reviewed(middle)).status_code, 302)
        middle.refresh_from_db()
        last = middle.replaced_by
        self.assertEqual(last.replaces.replaces, self.original)
        self.assertEqual(LabResult.objects.active().get().report, last)
        with self.assertRaises(IntegrityError), transaction.atomic():
            LabReport.objects.filter(pk=last.pk).update(replaced_by=self.original)

    def test_similarity_ignores_archived_header_but_checks_other_current_reports(self):
        data = self.reviewed()
        data.update(report_number='NEW', action='review')
        self.assertFalse(self.client.post(self.replace, data).context['similar_warning'])
        LabReport.objects.create(patient=self.patient, report_number='NEW')
        response = self.client.post(self.replace, data)
        self.assertTrue(response.context['similar_warning'])
        data.update(action='save', review_proof=response.context['review_proof'])
        self.assertEqual(self.client.post(self.replace, data).status_code, 302)
        self.assertFalse(self.client.post(self.url, self.payload('review')).context['similar_warning'])
