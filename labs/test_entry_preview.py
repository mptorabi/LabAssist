"""Synthetic web round trips for Phase 7A.4."""
from django.test import TestCase

from . import test_submissions as submissions
from .models import LabResult


class PreviewTests(TestCase):
    setUp = submissions.SubmissionTests.setUp
    payload = submissions.SubmissionTests.payload
    counts = submissions.SubmissionTests.counts
    single = submissions.SubmissionTests.single

    def test_bound_edit_save_replay(self):
        url, data = self.single()
        data.update(value='  ≤۱۲.۵۰  ', result_kind='numeric', number_text='999', parse_status='parsed')
        response = self.client.post(url, dict(data, action='preview'))
        self.assertContains(response, '≤ 12.5')
        self.assertContains(response, 'Bound, not an exact number')
        self.assertNotContains(response, 'name="number_text"')
        self.assertEqual(response.context['submission_token'], data['submission_token'])
        edit = self.client.post(url, dict(data, action='edit'))
        self.assertEqual(edit.context['form']['value'].value(), data['value'])
        self.assertEqual(self.counts(), (0, 0, 0, 0))
        data.update(action='save')
        self.assertEqual(self.client.post(url, data).status_code, 302)
        self.assertEqual(self.client.post(url, data).status_code, 409)
        row = LabResult.objects.get()
        self.assertEqual((row.value, row.result_kind), (data['value'], 'numeric'))
        self.assertEqual((row.structured_kind, row.comparison_operator, row.number_text),
                         ('bound', 'le', '12.5'))

    def test_uncertainty_and_escaped_text(self):
        url, data = self.single()
        for kind, value, expected in [('', '42', 'Ambiguous:'), ('numeric', '2,1', 'Unsupported'),
                                      ('qualitative', '42', 'Conflict:'), ('text', '<tag>', 'Text as reported')]:
            response = self.client.post(url, dict(data, action='preview', value=value, result_kind=kind))
            self.assertContains(response, expected)
            self.assertNotContains(response, '<tag>')
        self.assertContains(response, '&lt;tag&gt;')
        self.assertEqual(self.counts(), (0, 0, 0, 0))

    def test_invalid_input_no_preview(self):
        url, data = self.single()
        response = self.client.post(url, dict(data, action='preview', value='   '))
        self.assertTrue(response.context['form'].errors)
        self.assertIsNone(response.context['preview'])
        self.assertEqual(self.counts(), (0, 0, 0, 0))

    def test_multiple_actions_never_write(self):
        url, data = self.single()
        self.client.post(url, dict(data, action=['preview', 'save']))
        self.client.post(self.url, dict(self.payload(), action=['review', 'save']))
        self.assertEqual(self.counts(), (0, 0, 0, 0))

    def test_report_matches_single_and_skips_blank_rows(self):
        url, data = self.single()
        one = self.client.post(url, dict(data, action='preview', value=' 12.50 ', result_kind='numeric'))
        report = self.payload('review')
        report['results-0-result_kind'] = 'numeric'
        review = self.client.post(self.url, report)
        self.assertContains(review, 'Exact number', count=1)
        self.assertEqual(review.context['review_rows'][0]['preview'], one.context['preview'])
        self.assertEqual(self.counts(), (0, 0, 0, 0))

    def test_group_recomputes_and_ignores_derived_fields(self):
        data = self.payload('review')
        data.update({'results-0-result_kind': 'numeric', 'results-0-number_text': '999'})
        self.assertContains(self.client.post(self.url, data), 'Exact number')
        data['results-0-value'] = ' <5 '
        self.assertContains(self.client.post(self.url, data), 'Bound, not an exact number')
        self.assertEqual(self.counts(), (0, 0, 0, 0))
        self.assertEqual(self.client.post(self.url, dict(data, action='save')).status_code, 302)
        row = LabResult.objects.get()
        self.assertEqual(row.value, ' <5 ')
        self.assertEqual((row.structured_kind, row.comparison_operator, row.number_text),
                         ('bound', 'lt', '5'))
