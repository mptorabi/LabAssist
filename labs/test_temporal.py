"""Synthetic fixtures only. No production records or external services."""
from datetime import timedelta
from io import StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from core.audit import correct_record, create_record
from core.models import RecordAudit
from core.temporal import AFTER_ISSUE, BEFORE_BIRTH, LINKED_CONFLICT
from patients.models import Patient
from .models import LabReport, LabResult, LabTest
from . import test_report_workflow as workflow


class TemporalTests(TestCase):
    def setUp(self):
        self.actor = get_user_model().objects.create_superuser('synthetic-reviewer')
        self.today = timezone.localdate()
        self.birth = self.today - timedelta(days=10)
        self.before = self.birth - timedelta(days=1)
        self.issue = self.today - timedelta(days=1)
        self.future = self.today + timedelta(days=1)
        self.patient = Patient.objects.create(full_name='Synthetic Only', date_of_birth=self.birth)
        self.test = LabTest.objects.create(code='TEMP_A', name='Synthetic test')

    def report(self, day):
        return LabReport(patient=self.patient, report_date=day)

    def result(self, day, report=None):
        return LabResult(patient=self.patient, report=report, lab_test=self.test, value='7', test_date=day)

    def invalid(self, obj, field, message=None):
        with self.assertRaises(ValidationError) as error:
            obj.full_clean()
        self.assertIn(field, error.exception.message_dict)
        if message:
            self.assertIn(message, error.exception.message_dict[field])

    def correct(self, obj, **values):
        return correct_record(type(obj), obj.pk, obj.revision, values, 'Synthetic verification', self.actor)

    def test_birth_day_allowed(self):
        self.result(self.birth).full_clean()

    def test_today_allowed(self):
        self.result(self.today).full_clean()

    def test_issue_day_allowed(self):
        report = create_record(self.report(self.issue), self.actor)
        self.result(self.issue, report).full_clean()

    def test_all_same_day(self):
        report = create_record(self.report(self.birth), self.actor)
        self.result(self.birth, report).full_clean()

    def test_standalone_before_birth(self):
        self.invalid(self.result(self.before), 'test_date', BEFORE_BIRTH)

    def test_issue_before_birth(self):
        self.invalid(self.report(self.before), 'report_date', BEFORE_BIRTH)

    def test_after_issue_generic_error(self):
        report = create_record(self.report(self.issue), self.actor)
        self.invalid(self.result(self.today, report), 'test_date', LINKED_CONFLICT)

    def test_future_result(self):
        self.invalid(self.result(self.future), 'test_date')

    def test_future_report(self):
        self.invalid(self.report(self.future), 'report_date')

    def test_unknown_birth_not_filled(self):
        self.correct(self.patient, date_of_birth=None)
        create_record(self.result(self.before), self.actor)
        self.patient.refresh_from_db()
        self.assertIsNone(self.patient.date_of_birth)

    def test_unknown_issue_and_raw_text(self):
        report = self.report(None)
        report.collection_time_text = '1899? local'
        report.received_time_text = 'unreadable'
        create_record(report, self.actor)
        create_record(self.result(self.today, report), self.actor)
        report.refresh_from_db()
        self.assertEqual((report.report_date, report.collection_time_text, report.received_time_text),
                         (None, '1899? local', 'unreadable'))

    def test_birth_change_checks_standalone(self):
        create_record(self.result(self.birth), self.actor)
        self.patient.date_of_birth = self.issue
        self.invalid(self.patient, 'date_of_birth', LINKED_CONFLICT)

    def test_birth_change_checks_report(self):
        create_record(self.report(self.birth), self.actor)
        self.patient.date_of_birth = self.today
        self.invalid(self.patient, 'date_of_birth', LINKED_CONFLICT)

    def test_failed_report_correction_rolls_back(self):
        report = create_record(self.report(None), self.actor)
        create_record(self.result(self.today, report), self.actor)
        revision = report.revision
        with self.assertRaises(ValidationError):
            self.correct(report, report_date=self.issue)
        report.refresh_from_db()
        self.assertEqual((report.report_date, report.revision, RecordAudit.objects.count()), (None, revision, 2))

    def test_failed_result_correction(self):
        report = create_record(self.report(self.issue), self.actor)
        row = create_record(self.result(self.birth, report), self.actor)
        with self.assertRaises(ValidationError):
            self.correct(row, test_date=self.today)
        row.refresh_from_db()
        self.assertEqual(row.test_date, self.birth)
        self.assertEqual(RecordAudit.objects.count(), 2)

    def test_legacy_result_unrelated_edit(self):
        row = self.result(self.before)
        row.save()
        self.assertEqual(self.correct(row, notes='Synthetic').test_date, self.before)

    def test_legacy_report_unrelated_edit(self):
        report = self.report(self.future)
        report.save()
        self.assertEqual(self.correct(report, notes='Synthetic').report_date, self.future)

    def test_legacy_patient_unrelated_edit(self):
        Patient.objects.filter(pk=self.patient.pk).update(date_of_birth=self.future)
        updated = self.correct(self.patient, full_name='New synthetic')
        self.assertEqual(updated.date_of_birth, self.future)

    def test_legacy_conflict_replaced_by_conflict(self):
        row = self.result(self.before)
        row.save()
        with self.assertRaises(ValidationError):
            self.correct(row, test_date=self.before - timedelta(days=1))

    def test_legacy_repair_audited(self):
        row = self.result(self.before)
        row.save()
        self.correct(row, test_date=self.birth)
        entry = RecordAudit.objects.get()
        self.assertEqual(entry.before['test_date'], self.before.isoformat())
        self.assertEqual(entry.after['test_date'], self.birth.isoformat())

    def test_context_before_birth(self):
        self.patient.medications = 'Synthetic'
        self.patient.medications_as_of = self.before
        self.invalid(self.patient, 'medications_as_of', BEFORE_BIRTH)

    def test_summary_counts_only(self):
        self.report(self.before).save()
        self.result(self.before).save()
        output = StringIO()
        call_command('summarize_date_conflicts', stdout=output)
        self.assertEqual(output.getvalue().splitlines(), ['Patient: 0', 'LabReport: 1', 'LabResult: 1'])
        self.assertEqual(LabResult.objects.get().test_date, self.before)
        self.assertFalse(RecordAudit.objects.exists())

    def test_single_entry_bound_to_patient(self):
        self.client.force_login(self.actor)
        response = self.client.post(reverse('labs:result_create', args=[self.patient.pk]), {
            'lab_test': self.test.pk, 'test_date': self.before.isoformat(), 'value': '7'})
        self.assertContains(response, BEFORE_BIRTH)
        self.assertFalse(LabResult.objects.exists())


class TemporalEntryTests(TestCase):
    setUp = workflow.ReportWorkflowTests.setUp
    payload = workflow.ReportWorkflowTests.payload
    assert_not_saved = workflow.ReportWorkflowTests.assert_not_saved

    def test_review_default_before_birth(self):
        self.patient.date_of_birth = self.day + timedelta(days=1)
        self.patient.save()
        response = self.client.post(self.url, self.payload('review'))
        self.assertContains(response, BEFORE_BIRTH)
        self.assertFalse(response.context['reviewing'])
        self.assert_not_saved()

    def test_direct_save_invalid_override(self):
        data = self.payload()
        data.update({'report_date': self.day.isoformat(), 'results-1-value': '3',
                     'results-1-test_date': (self.day + timedelta(days=1)).isoformat()})
        self.assertContains(self.client.post(self.url, data), AFTER_ISSUE)
        self.assert_not_saved()
        self.assertFalse(RecordAudit.objects.exists())

    def test_override_replaces_unused_default(self):
        data = self.payload()
        issue = self.day - timedelta(days=1)
        data.update({'report_date': issue.isoformat(), 'results-0-test_date': issue.isoformat()})
        self.assertEqual(self.client.post(self.url, data).status_code, 302)
        self.assertEqual(LabResult.objects.get().test_date, issue)
        self.assertEqual(RecordAudit.objects.count(), 2)

    def test_late_conflict_rolls_back_first_row_and_audit(self):
        data = self.payload()
        data['results-1-value'] = '5'

        def save(record, actor):
            if isinstance(record, LabResult) and record.lab_test_id == self.b.pk:
                raise ValidationError({'test_date': LINKED_CONFLICT})
            return create_record(record, actor)

        with patch('labs.report_views.create_record', side_effect=save):
            self.assertContains(self.client.post(self.url, data), LINKED_CONFLICT)
        self.assert_not_saved()
        self.assertFalse(RecordAudit.objects.exists())
