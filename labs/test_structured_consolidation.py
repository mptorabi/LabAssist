"""Synthetic journeys across the Phase 7A application boundaries."""
from datetime import timedelta
from io import BytesIO

from django.contrib.auth.models import Permission
from django.test import TestCase
from django.urls import reverse
from pypdf import PdfReader

from core.audit import correct_record, create_record, snapshot
from core.models import RecordAudit
from . import test_report_replacement as replacement, test_submissions as submissions
from .models import LabReport, LabResult, SubmissionReceipt
from .result_structure_inventory import summarize_result_structure
from .structured_parser import derive
from .structured_schema_v1 import FIELDS, PAYLOAD
from .voiding import void_result


def stored(row):
    return {name: getattr(row, name) for name in FIELDS}


class StructuredJourneyTests(TestCase):
    setUp = submissions.SubmissionTests.setUp
    single = submissions.SubmissionTests.single
    payload = submissions.SubmissionTests.payload
    counts = submissions.SubmissionTests.counts

    def allow_edits(self):
        self.user.user_permissions.add(Permission.objects.get(codename='change_labresult'))

    def test_review_both_paths_confirm_replay_and_export(self):
        raw = '<0007.500'
        url, single = self.single()
        single.update(action='preview', value=raw, result_kind='numeric')
        group = self.payload('review')
        group.update({'results-0-value': raw, 'results-0-result_kind': 'numeric'})
        preview = self.client.post(url, single)
        review = self.client.post(self.url, group)
        self.assertEqual(preview.context['preview']['display'], '< 7.5')
        self.assertEqual(review.context['review_rows'][0]['preview'], preview.context['preview'])
        self.assertEqual(self.counts(), (0, 0, 0, 0))
        for target, data, response in ((url, single, preview), (self.url, group, review)):
            data.update(action='confirm', review_proof=response.context['review_proof'])
            self.assertEqual(self.client.post(target, data).status_code, 302)
            self.assertEqual(self.client.post(target, data).status_code, 409)
        self.assertEqual(self.counts(), (2, 1, 2, 3))
        expected = derive(raw, 'numeric', self.a.pk).storage_fields()
        for row in LabResult.objects.all():
            self.assertEqual((row.lab_test_id, row.value, row.result_kind), (self.a.pk, raw, 'numeric'))
            self.assertEqual(stored(row), expected)
            self.assertEqual((row.structured_kind, row.comparison_operator, row.number_text),
                             ('bound', 'lt', '7.5'))
            event = RecordAudit.objects.get(record_type='labs.labresult', record_id=row.pk)
            self.assertEqual((event.actor, event.after), (self.user, snapshot(row)))
        linked = LabResult.objects.get(report__isnull=False)
        pdf = reverse('labs:report_pdf', args=[self.patient.pk, linked.report_id])
        response = self.client.get(pdf)
        self.assertEqual(response.status_code, 200)
        text = '\n'.join(page.extract_text() for page in PdfReader(BytesIO(response.content)).pages)
        self.assertIn(raw, text)
        self.assertNotIn(linked.rule_set_key, text)
        self.assertNotIn('Bound, not an exact number', text)
        self.assertEqual(summarize_result_structure()['active']['parsed'], 2)
        self.assertEqual(self.counts(), (2, 1, 2, 3))

    def test_audited_changes_move_one_observation_between_inventory_states(self):
        self.allow_edits()
        self.user.user_permissions.add(Permission.objects.get(codename='void_labresult'))
        row = create_record(LabResult(patient=self.patient, lab_test=self.a, test_date=self.day,
                                      value=' 12.50 ', result_kind='numeric'), self.user)
        self.assertEqual(row.number_text, '12.5')
        for revision, (changes, status, reason) in enumerate([
            ({'result_kind': 'qualitative'}, 'conflict', 'classification_mismatch'),
            ({'result_kind': ''}, 'ambiguous', 'context_required'),
            ({'value': '1,5', 'result_kind': 'numeric'}, 'unsupported', 'syntax'),
        ], 1):
            before = snapshot(row)
            row = correct_record(LabResult, row.pk, row.revision, changes, 'Synthetic edit', self.user)
            row.refresh_from_db()
            self.assertEqual((row.revision, row.parse_status, row.parse_reason), (revision, status, reason))
            self.assertEqual(row.value, changes.get('value', before['value']))
            self.assertIsNone(row.structured_kind)
            self.assertTrue(all(getattr(row, key) is None for key in PAYLOAD))
            event = RecordAudit.objects.get(revision=revision)
            self.assertEqual((event.before, event.after, event.actor), (before, snapshot(row), self.user))
            active = summarize_result_structure(by_reason=True)['active']
            self.assertEqual((active['total'], active[status], active['reasons'][status][reason]), (1, 1, 1))
        before = snapshot(row)
        void_result(actor=self.user, patient_pk=self.patient.pk, result_pk=row.pk,
                    revision=row.revision, reason='Synthetic retirement')
        row.refresh_from_db()
        groups = summarize_result_structure(by_reason=True)
        self.assertEqual(groups['active']['total'], 0)
        self.assertEqual(groups['voided'], active)
        event = RecordAudit.objects.get(action='void')
        self.assertEqual((event.before, event.after), (before, snapshot(row)))
        self.assertEqual(RecordAudit.objects.count(), 5)

    def test_revoking_audit_hides_prior_source_on_next_request(self):
        self.allow_edits()
        review = Permission.objects.get(codename='view_recordaudit')
        self.user.user_permissions.add(review)
        row = create_record(LabResult(patient=self.patient, lab_test=self.a, test_date=self.day,
                                      value='71829.50', result_kind='numeric'), self.user)
        correct_record(LabResult, row.pk, 0, {'value': '<5'}, 'PRIVATE78', self.user)
        url = reverse('labs:result_corrections', args=[self.patient.pk, row.pk])
        self.assertContains(self.client.get(url), 'PRIVATE78')
        self.user.user_permissions.remove(review)
        page = self.client.get(url, {'page': '1'})
        self.assertNotContains(page, 'PRIVATE78')
        self.assertNotContains(page, '71829.50')
        self.assertIsNone(page.context['history'])
        self.assertEqual(RecordAudit.objects.count(), 2)

    def test_correction_recomputes_both_charts_without_backfilling_legacy(self):
        self.allow_edits()
        report = LabReport.objects.create(patient=self.patient, specimen='S', laboratory_name='Lab')
        common = dict(patient=self.patient, lab_test=self.a, report=report, unit='U', result_kind='numeric')
        legacy = LabResult.objects.create(**common, test_date=self.day - timedelta(days=1), value='1')
        row = create_record(LabResult(**common, test_date=self.day, value='<2.00'), self.user)
        history = reverse('patients:lab_history', args=[self.patient.pk, self.a.pk])
        comparison = reverse('patients:comparison', args=[self.patient.pk])
        for exact in (False, True):
            if exact:
                row = correct_record(LabResult, row.pk, 0, {'value': '2.00'}, 'Synthetic edit', self.user)
            left = self.client.get(history)
            right = self.client.get(comparison, {'tests': [self.a.pk]})
            for sections in ([left.context], right.context['sections']):
                formats = {item['result'].pk: item['stored_format'] for section in sections
                           for item in section['history_rows']}
                self.assertEqual(formats, {legacy.pk: 'No stored structure',
                                           row.pk: 'Exact number' if exact else 'Threshold'})
                points = [point['result'].pk for section in sections
                          for chart in section['history_charts'] for point in chart['points']]
                self.assertEqual(points, [legacy.pk, row.pk] if exact else [])
            legacy.refresh_from_db()
            self.assertEqual(stored(legacy), dict.fromkeys(FIELDS))
            self.assertEqual((legacy.value, legacy.revision), ('1', 0))
            self.assertEqual(summarize_result_structure()['active']['unprocessed'], 1)
        self.assertEqual(RecordAudit.objects.count(), 2)


class ReplacementJourneyTests(TestCase):
    setUp = replacement.ReplacementTests.setUp
    payload = replacement.ReplacementTests.payload
    route = replacement.ReplacementTests.route
    add_row = replacement.ReplacementTests.add_row
    reviewed = replacement.ReplacementTests.reviewed
    replace_once = replacement.ReplacementTests.replace_once

    def test_void_between_reviews_requires_fresh_replacement(self):
        other = self.add_row(self.b)
        row = correct_record(LabResult, self.row.pk, 0, {'value': '<78', 'result_kind': 'numeric'},
                             'Synthetic correction', self.user)
        stale = self.reviewed()
        void_result(actor=self.user, patient_pk=self.patient.pk, result_pk=row.pk,
                    revision=row.revision, reason='Prior retirement')
        row.refresh_from_db()
        retired = snapshot(row)
        events = list(RecordAudit.objects.order_by('pk').values())
        self.assertEqual(self.client.post(self.replace, stale).status_code, 409)
        self.assertFalse(SubmissionReceipt.objects.exists())
        self.assertEqual(list(RecordAudit.objects.order_by('pk').values()), events)
        self.assertEqual(list(LabResult.objects.active()), [other])
        successor = self.replace_once()
        row.refresh_from_db()
        self.assertEqual((snapshot(row), row.revision), (retired, 2))
        self.assertEqual(LabResult.objects.active().get().report_id, successor.pk)
        self.assertEqual(self.client.get(self.route('report_pdf')).status_code, 409)
        groups = summarize_result_structure()
        self.assertEqual((groups['voided']['parsed'], groups['voided']['unprocessed']), (1, 1))
        self.assertEqual(groups['active']['total'], 1)
