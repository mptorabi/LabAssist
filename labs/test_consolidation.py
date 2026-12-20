"""Cross-phase acceptance with synthetic records only. No production fixtures."""
from datetime import timedelta
from io import BytesIO

from django.contrib.auth.models import Permission
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from pypdf import PdfReader

from core.audit import correct_record
from core.models import RecordAudit
from . import test_report_workflow as workflow
from .models import LabReport, LabResult, SubmissionReceipt
from .voiding import void_result


class ConsolidationTests(TestCase):
    payload = workflow.ReportWorkflowTests.payload

    def setUp(self):
        workflow.ReportWorkflowTests.setUp(self)
        self.user.user_permissions.add(*Permission.objects.filter(
            content_type__app_label='labs', codename__in=(
                'replace_labreport', 'void_labresult', 'change_labreport', 'change_labresult',
            )))
        self.entry = self.payload()
        self.entry.update({'results-0-value': 'OLDVALUE67', 'results-1-value': 'SECOND67',
                           'report_date': self.day.isoformat()})
        self.assertEqual(self.client.post(self.url, self.entry).status_code, 302)
        self.source = LabReport.objects.get()
        self.first = self.source.results.get(lab_test=self.a)
        self.second = self.source.results.get(lab_test=self.b)

    def route(self, name, record):
        return reverse('labs:' + name, args=[record.patient_id, record.pk])

    def review(self):
        url = self.route('report_replace', self.source)
        data = self.payload('review')
        data.update({'submission_token': self.client.get(url).context['submission_token'],
                     'default_test_date': (self.day + timedelta(days=1)).isoformat(),
                     'results-0-value': 'NEWVALUE67'})
        response = self.client.post(url, data)
        self.assertTrue(response.context['review_proof'])
        data.update(action='save', review_proof=response.context['review_proof'],
                    confirm_replace='yes', reason='ReplacementReason67')
        return url, data

    def replace(self):
        url, data = self.review()
        self.assertEqual(self.client.post(url, data).status_code, 302)
        self.source.refresh_from_db()
        return self.source.replaced_by

    def void(self, row):
        void_result(actor=self.user, patient_pk=self.patient.pk, result_pk=row.pk,
                    revision=row.revision, reason='PriorVoid67')

    def test_correct_void_replace_and_replay_preserve_attribution(self):
        correct_record(LabResult, self.first.pk, 0, {'value': 'CORRECTED67'}, 'Edit67', self.user)
        self.void(self.second)
        current = self.replace()
        self.assertEqual(self.client.post(self.url, self.entry).status_code, 409)
        self.assertEqual(SubmissionReceipt.objects.count(), 2)
        self.assertEqual(LabReport.objects.count(), 2)
        self.assertEqual(LabResult.objects.active().get(), current.results.get())
        for row, expected in ((self.first, [('create', 0), ('correct', 1), ('void', 2)]),
                              (self.second, [('create', 0), ('void', 1)])):
            events = RecordAudit.objects.filter(record_type='labs.labresult', record_id=row.pk)
            self.assertEqual(list(events.order_by('revision').values_list('action', 'revision')), expected)
            self.assertFalse(events.exclude(actor=self.user).exists())
        self.assertEqual(events.get(action='void').reason, 'PriorVoid67')
        self.assertTrue(RecordAudit.objects.filter(record_type='labs.labreport', record_id=self.source.pk,
                                                    action='replace', actor=self.user).exists())

    def test_temporal_failure_does_not_invalidate_review_or_increment_revision(self):
        url, data = self.review()
        with self.assertRaises(ValidationError):
            correct_record(LabResult, self.first.pk, 0, {'test_date': self.day + timedelta(days=1)},
                           'After report issue', self.user)
        self.first.refresh_from_db()
        self.assertEqual((self.first.test_date, self.first.revision), (self.day, 0))
        self.assertFalse(RecordAudit.objects.filter(action='correct').exists())
        self.assertEqual(self.client.post(url, data).status_code, 302)

    def test_intervening_void_requires_new_review_without_partial_successor(self):
        url, data = self.review()
        self.void(self.second)
        self.assertEqual(self.client.post(url, data).status_code, 409)
        self.assertEqual(LabReport.objects.count(), 1)
        self.assertEqual(SubmissionReceipt.objects.count(), 1)
        self.assertEqual(self.source.results.active().get(), self.first)
        self.assertEqual(self.replace().results.get().value, 'NEWVALUE67')

    def test_history_and_comparison_show_only_successor(self):
        new = self.replace().results.get()
        history = self.client.get(reverse('patients:lab_history', args=[self.patient.pk, self.a.pk]))
        comparison = self.client.get(reverse('patients:comparison', args=[self.patient.pk]),
                                     {'tests': [self.a.pk]})
        self.assertEqual(len(comparison.context['sections']), 1)
        for group in (history.context, comparison.context['sections'][0]):
            self.assertEqual([r['result'] for r in group['history_rows']], [new])
            self.assertEqual(group['history_charts'], [])
        for page in (history, comparison):
            self.assertContains(page, 'NEWVALUE67')
            self.assertNotContains(page, 'OLDVALUE67')
            self.assertIn('no-store', page['Cache-Control'])

    def test_void_removes_one_of_two_eligible_points_in_both_views(self):
        for offset in (3, 4):
            report = LabReport.objects.create(patient=self.patient, specimen='Serum', laboratory_name='Lab67')
            row = LabResult.objects.create(patient=self.patient, report=report, lab_test=self.a,
                                           test_date=self.day - timedelta(days=offset), unit='U',
                                           result_kind='numeric', value=str(offset))
        for expected in (1, 0):
            history = self.client.get(reverse('patients:lab_history', args=[self.patient.pk, self.a.pk]))
            comparison = self.client.get(reverse('patients:comparison', args=[self.patient.pk]),
                                         {'tests': [self.a.pk]})
            self.assertEqual(len(history.context['history_charts']), expected)
            self.assertEqual(sum(len(g['history_charts']) for g in comparison.context['sections']), expected)
            if expected:
                self.void(row)

    def test_pdf_omits_earlier_retired_value_but_keeps_active_history(self):
        LabResult.objects.create(patient=self.patient, lab_test=self.a, test_date=self.day,
                                 value='ACTIVE67')
        current = self.replace()
        self.assertEqual(self.client.get(self.route('report_pdf', self.source)).status_code, 409)
        response = self.client.get(self.route('report_pdf', current))
        self.assertEqual(response.status_code, 200)
        text = '\n'.join(page.extract_text() for page in PdfReader(BytesIO(response.content)).pages)
        self.assertIn('ACTIVE67', text)
        self.assertIn('NEWVALUE67', text)
        self.assertNotIn('OLDVALUE67', text)
        self.assertNotIn('ReplacementReason67', text)

    def test_archived_event_visibility_tracks_audit_grant(self):
        self.replace()
        audit = Permission.objects.get(content_type__app_label='core', codename='view_recordaudit')
        for name, record in (('result_corrections', self.first), ('report_corrections', self.source)):
            url = self.route(name, record)
            self.assertIsNone(self.client.get(url).context['history'])
            self.user.user_permissions.add(audit)
            self.assertContains(self.client.get(url), 'ReplacementReason67')
            self.user.user_permissions.remove(audit)
            response = self.client.get(url)
            self.assertNotContains(response, 'ReplacementReason67')
            self.assertFalse(response.context['can_change'])
            self.assertEqual(self.client.post(url, {}).status_code, 409)

    def test_mixed_replacement_endpoints_fail_closed_in_both_directions(self):
        foreign = LabReport.objects.create(patient=self.other)
        LabReport.objects.filter(pk=self.source.pk).update(replaced_by=foreign)
        for report, neighbor in ((self.source, foreign), (foreign, self.source)):
            page = self.client.get(reverse('labs:report_list', args=[report.patient_id]))
            self.assertContains(page, 'inconsistent patient links')
            self.assertNotContains(page, f'#{neighbor.pk}<')
            self.assertNotContains(page, f'replaces #{neighbor.pk}')
            for name in ('report_detail', 'report_pdf', 'report_replace', 'report_corrections'):
                with self.subTest(route=name, report=report.pk):
                    response = self.client.get(self.route(name, report))
                    self.assertEqual(response.status_code, 409)
                    self.assertIn('no-store', response['Cache-Control'])
        self.assertEqual(SubmissionReceipt.objects.count(), 1)

    def test_mixed_link_blocks_validation_and_writes_after_form_open(self):
        predecessor = self.source
        target = LabReport.objects.create(patient=self.other)
        predecessor.replaced_by = target
        with self.assertRaises(ValidationError):
            predecessor.full_clean()
        predecessor.refresh_from_db()
        url = self.route('report_replace', target)
        token = self.client.get(url).context['submission_token']
        LabReport.objects.filter(pk=predecessor.pk).update(replaced_by=target)
        target.refresh_from_db()
        with self.assertRaises(ValidationError):
            target.full_clean()
        self.assertEqual(self.client.post(url, {'action': 'save', 'submission_token': token}).status_code, 409)
        self.assertEqual(self.client.post(self.route('report_corrections', target), {}).status_code, 409)
        self.assertEqual(SubmissionReceipt.objects.count(), 1)
        self.assertEqual(LabReport.objects.count(), 2)
        self.assertFalse(RecordAudit.objects.exclude(action='create').exists())

    def test_valid_chain_keeps_both_navigation_directions(self):
        current = self.replace()
        for report, neighbor in ((self.source, current), (current, self.source)):
            page = self.client.get(self.route('report_detail', report))
            self.assertContains(page, self.route('report_detail', neighbor))
        listing = self.client.get(self.list_url)
        self.assertContains(listing, f'replaces #{self.source.pk}')
        self.assertNotContains(listing, 'inconsistent patient links')
