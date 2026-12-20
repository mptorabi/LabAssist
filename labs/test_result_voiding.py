"""Phase 6C.4: synthetic records only."""
from datetime import date
from io import BytesIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.exceptions import PermissionDenied, ValidationError
from django.test import Client, TestCase
from django.urls import reverse
from pypdf import PdfReader

from core.audit import StaleRecord, correct_record, create_record, snapshot
from core.models import RecordAudit
from patients.models import Patient
from .history import grouped_history
from .models import LabReport, LabResult, LabTest
from .submissions import review_challenge
from .voiding import void_result


class ResultVoidTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username='synthetic-reviewer')
        self.user.user_permissions.set(Permission.objects.filter(codename__in=[
            'view_patient', 'view_labresult', 'view_labreport', 'add_labresult',
            'change_labresult', 'void_labresult',
        ]))
        self.client.force_login(self.user)
        self.patient = Patient.objects.create(full_name='Synthetic A')
        self.other = Patient.objects.create(full_name='Synthetic B')
        self.test = LabTest.objects.create(name='Synthetic Test', code='VOID_SAMPLE')
        self.report = LabReport.objects.create(patient=self.patient, report_number='DEMO-01')
        self.result = self.row('EXCLUDED_VALUE', 2, self.report)
        args = [self.patient.pk, self.result.pk]
        self.url = reverse('labs:result_void', args=args)
        self.detail = reverse('labs:result_report', args=args)
        self.history = reverse('labs:result_corrections', args=args)
        self.archive = reverse('labs:voided_results', args=[self.patient.pk])
        self.reason = 'Duplicate synthetic entry'

    def row(self, value, day, report=None):
        return LabResult.objects.create(patient=self.patient, lab_test=self.test, report=report,
                                        value=value, unit='U', test_date=date(2025, 1, day))

    def payload(self):
        response = self.client.get(self.url)
        self.assertContains(response, 'Permanently void this result')
        return {'proof': response.context['form']['proof'].value(), 'confirm': 'on', 'reason': self.reason}

    def void(self, row=None, **changes):
        row = row or self.result
        args = dict(patient_pk=self.patient.pk, result_pk=row.pk, actor=self.user,
                    revision=row.revision, reason=self.reason)
        return void_result(**{**args, **changes})

    def assert_untouched(self):
        self.result.refresh_from_db()
        self.assertIsNone(self.result.voided_at)
        self.assertEqual(self.result.revision, 0)
        self.assertFalse(RecordAudit.objects.exists())

    def test_get_cancel_and_method_safety(self):
        self.assertContains(self.client.get(self.detail), 'Void this result')
        self.assertIn('no-store', self.client.get(self.url)['Cache-Control'])
        self.assertEqual(self.client.delete(self.url).status_code, 405)
        self.assertEqual(self.client.post(self.archive).status_code, 405)
        self.assert_untouched()

    def test_csrf_and_login(self):
        client = Client(enforce_csrf_checks=True)
        self.assertEqual(client.get(self.url).status_code, 302)
        client.force_login(self.user)
        self.assertEqual(client.post(self.url, self.payload()).status_code, 403)
        self.assert_untouched()

    def test_each_permission_required_on_get_and_post(self):
        data = self.payload()
        for code in ('view_patient', 'view_labresult', 'void_labresult'):
            permission = Permission.objects.get(codename=code)
            self.user.user_permissions.remove(permission)
            self.assertEqual(self.client.get(self.url).status_code, 403)
            self.assertEqual(self.client.post(self.url, data).status_code, 403)
            with self.assertRaises(PermissionDenied):
                self.void(actor=get_user_model().objects.get(pk=self.user.pk))
            self.user.user_permissions.add(permission)
        self.assert_untouched()

    def test_reader_sees_state_not_action(self):
        self.user.user_permissions.remove(Permission.objects.get(codename='void_labresult'))
        self.assertNotContains(self.client.get(self.detail), 'Void this result')
        self.assert_untouched()

    def test_wrong_patient_and_cross_result_proof(self):
        data = self.payload()
        wrong = reverse('labs:result_void', args=[self.other.pk, self.result.pk])
        self.assertEqual(self.client.post(wrong, data).status_code, 404)
        with self.assertRaises(StaleRecord):
            self.void(patient_pk=self.other.pk)
        another = self.row('separate', 3)
        url = reverse('labs:result_void', args=[self.patient.pk, another.pk])
        self.assertEqual(self.client.post(url, data).status_code, 409)
        self.assert_untouched()

    def test_invalid_reason_confirmation_or_proof(self):
        data = self.payload()
        for changes in ({'reason': '  '}, {'reason': 'x' * 1001}, {'confirm': ''},
                        {'confirm': 'no'}, {'proof': ''}, {'proof': 'forged'},
                        {'confirm': ['on', 'on']}, {'reason': ['one', 'two']}):
            response = self.client.post(self.url, {**data, **changes})
            self.assertIn(response.status_code, (200, 409))
            self.assert_untouched()
        for reason in (' ', 'x' * 1001):
            with self.assertRaises(ValidationError):
                self.void(reason=reason)
        self.assert_untouched()

    def test_expired_proof(self):
        data = self.payload()
        with patch('django.core.signing.time.time', return_value=4102444800):
            self.assertEqual(self.client.post(self.url, data).status_code, 409)
        self.assert_untouched()

    def test_success_one_event_no_source_mutation_or_replay(self):
        before = snapshot(self.result)
        data = self.payload()
        response = self.client.post(self.url, {**data, 'reason': '  ' + self.reason + '  '})
        self.assertRedirects(response, self.detail)
        self.assertEqual(self.client.post(self.url, data).status_code, 409)
        self.result.refresh_from_db()
        self.assertIsNotNone(self.result.voided_at)
        self.assertIsNone(self.result.created_by)
        self.assertEqual(self.result.revision, 1)
        event = RecordAudit.objects.get()
        self.assertEqual((event.action, event.reason, event.revision), ('void', self.reason, 1))
        self.assertEqual((event.record_type, event.record_id), ('labs.labresult', self.result.pk))
        self.assertEqual((event.actor, event.actor_name), (self.user, self.user.username))
        self.assertEqual(event.before, before)
        self.assertEqual(event.after, snapshot(self.result))
        self.assertEqual({**event.after, 'voided_at': None}, before)
        with self.assertRaises(StaleRecord):
            self.void()
        self.assertEqual(RecordAudit.objects.count(), 1)

    def test_audit_failure_rolls_back_state_and_revision(self):
        data = self.payload()
        with patch('labs.voiding.log', side_effect=RuntimeError('synthetic failure')):
            with self.assertRaises(RuntimeError):
                self.client.post(self.url, data)
        self.assert_untouched()
        self.assertEqual(self.client.post(self.url, data).status_code, 302)

    def test_correct_then_stale_void(self):
        data = self.payload()
        correct_record(LabResult, self.result.pk, 0, {'value': 'revised'}, 'source checked', self.user)
        self.assertEqual(self.client.post(self.url, data).status_code, 409)
        with self.assertRaises(StaleRecord):
            self.void()
        self.assertEqual(RecordAudit.objects.get().action, 'correct')
        self.assertEqual(LabResult.objects.active().get().value, 'revised')

    def test_correction_blocked_after_void_even_with_current_revision(self):
        result = self.void()
        for revision in (0, result.revision):
            with self.assertRaises(StaleRecord):
                correct_record(LabResult, result.pk, revision, {'value': 'new'}, 'reason', self.user)
        self.assertEqual(self.client.post(self.history, {'revision': 1}).status_code, 409)
        self.assertNotContains(self.client.get(self.history), self.reason)
        self.user.user_permissions.add(Permission.objects.get(codename='view_recordaudit'))
        page = self.client.get(self.history)
        self.assertContains(page, self.reason)
        self.assertNotContains(page, 'Save correction and reason')
        self.assertEqual(RecordAudit.objects.count(), 1)

    def test_standalone_creator_and_prior_events_preserved(self):
        row = create_record(LabResult(patient=self.patient, lab_test=self.test,
                            value='15', test_date=date(2025, 1, 3)), self.user)
        row = correct_record(LabResult, row.pk, 0, {'value': '16'}, 'verified', self.user)
        result = self.void(row)
        self.assertEqual((result.created_by, result.report, result.value), (self.user, None, '16'))
        self.assertEqual(list(RecordAudit.objects.order_by('revision').values_list('action', flat=True)),
                         ['create', 'correct', 'void'])

    def test_patient_archive_and_report_retain_marked_result(self):
        sibling = self.row('KEEP_THIS', 3, self.report)
        self.void()
        response = self.client.get(reverse('patients:detail', args=[self.patient.pk]))
        self.assertContains(response, self.archive)
        self.assertNotContains(response, self.result.value)
        self.assertContains(response, sibling.value)
        self.assertContains(self.client.get(self.detail), 'VOIDED')
        self.assertContains(self.client.get(self.archive), self.detail)
        self.assertNotContains(self.client.get(reverse('labs:voided_results', args=[self.other.pk])), self.detail)
        report = self.client.get(reverse('labs:report_detail', args=[self.patient.pk, self.report.pk]))
        self.assertContains(report, 'VOIDED')
        self.assertContains(report, sibling.value)
        self.assertEqual(self.report.results.count(), 2)
        self.assertEqual(self.report.results.active().get(), sibling)

    def test_history_and_comparison_exclude_voids(self):
        self.void()
        url = reverse('patients:lab_history', args=[self.patient.pk, self.test.pk])
        self.assertContains(self.client.get(url), 'No active results')
        comparison = reverse('patients:comparison', args=[self.patient.pk])
        form = self.client.get(comparison).context['form']
        self.assertFalse(form.fields['tests'].queryset.exists())
        row = self.row('14', 3)
        self.assertEqual(list(self.client.get(url).context['lab_results']), [row])
        response = self.client.get(comparison, {'tests': [self.test.pk]})
        self.assertEqual(len(response.context['sections']), 1)
        self.assertNotContains(response, self.result.value)
        rows, _ = grouped_history(self.patient.lab_results.all())
        self.assertEqual([r['result'] for r in rows], [row])

    def test_pdf_excludes_voided_report_and_previous_values(self):
        earlier = self.row('EXCLUDED_HISTORY', 1)
        self.void(earlier)
        self.void()
        url = reverse('labs:report_pdf', args=[self.patient.pk, self.report.pk])
        for include in (False, True):
            if include:
                self.row('KEEP_THIS', 3, self.report)
            response = self.client.get(url)
            text = '\n'.join(p.extract_text() for p in PdfReader(BytesIO(response.content)).pages)
            self.assertNotIn('EXCLUDED', text)
            self.assertIn('Voided results omitted from this report: 1', text)
            self.assertIn('KEEP_THIS' if include else 'No active linked results.', text)

    def test_voided_dates_do_not_block_report_or_patient_correction(self):
        self.report.report_date = date(2025, 1, 1)
        self.patient.date_of_birth = date(2025, 1, 3)
        with self.assertRaises(ValidationError):
            self.report.full_clean()
        with self.assertRaises(ValidationError):
            self.patient.full_clean()
        self.void()
        self.patient.full_clean()
        self.report.full_clean()

    def test_sparse_matching_ignores_void_but_header_still_matches(self):
        header = dict(report_number='', laboratory_name='', report_date=None)
        rows = [dict(lab_test=self.test, test_date=self.result.test_date, value=self.result.value, unit='U')]
        def warning():
            return review_challenge(self.user, self.patient, 'synthetic', header, rows)[0]
        self.assertTrue(warning())
        self.void()
        self.assertFalse(warning())
        header['report_number'] = self.report.report_number
        self.assertTrue(warning())
