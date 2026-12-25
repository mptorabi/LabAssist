"""Cross-page acceptance tests. All records and labels here are synthetic."""
from datetime import date
from unittest.mock import Mock

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import RequestFactory, TestCase
from django.urls import reverse

from core.audit import correct_record, create_record
from core.models import RecordAudit
from labs.models import LabReport, LabResult, LabTest
from patients.models import Patient
from patients.views import patient_lab_history


class PlotConsistencyTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.patient = Patient.objects.create(full_name='Synthetic plot patient')
        cls.test = LabTest.objects.create(code='PLOT', name='Synthetic plot test', input_type='numeric')
        cls.user = get_user_model().objects.create_user(username='plot-reviewer')
        cls.user.user_permissions.add(*Permission.objects.filter(
            codename__in=['view_patient', 'view_labresult', 'view_labreport'],
        ))
        cls.report = LabReport.objects.create(
            patient=cls.patient, specimen='Sample A', laboratory_name='Synthetic Lab',
        )

    def setUp(self):
        self.client.force_login(self.user)
        self.history = reverse('patients:lab_history', args=[self.patient.pk, self.test.pk])
        self.comparison = reverse('patients:comparison', args=[self.patient.pk])

    def row(self, day=1, **changes):
        data = dict(patient=self.patient, lab_test=self.test, report=self.report,
                    test_date=date(2025, 1, day), result_kind='numeric',
                    unit='U', value=str(day), reference_range='0-10')
        return LabResult.objects.create(**{**data, **changes})

    def pages(self):
        return (self.client.get(self.history),
                self.client.get(self.comparison, {'tests': [self.test.pk]}))

    def assert_review(self, expected_series, excluded):
        """Compare membership, chronology, omissions and row reasons, not HTML alone."""
        history, comparison = self.pages()
        expected = [[obj.pk for obj in series] for series in expected_series]
        included = [pk for series in expected for pk in series]
        omitted = [obj.pk for obj in excluded]
        decisions = []
        for response, sections in [(history, [history.context]),
                                   (comparison, comparison.context['sections'])]:
            charts = [chart for section in sections for chart in section['history_charts']]
            rows = [row for section in sections for row in section['history_rows']]
            self.assertCountEqual(
                [[point['result'].pk for point in chart['points']] for chart in charts], expected,
            )
            self.assertCountEqual([row['result'].pk for row in rows], included + omitted)
            reasons = {row['result'].pk: row['reason'] for row in rows}
            self.assertCountEqual([pk for pk, reason in reasons.items() if reason], omitted)
            self.assertContains(response, '<svg', count=len(expected))
            self.assertContains(response, '<circle', count=len(included))
            for reason in set(reasons.values()) - {''}:
                self.assertContains(response, reason)
            for chart in charts:
                self.assertContains(response, f'id="chart-{chart["number"]}"', count=1)
                self.assertContains(response, f'href="#chart-{chart["number"]}"', count=chart['count'])
            decisions.append(reasons)
        self.assertEqual(*decisions)
        return decisions[0]

    def test_mixed_storage_decisions_and_original_text(self):
        base = dict(parser_version=1, rule_set_key='base:1', parse_status='parsed')
        legacy = self.row(1)
        exact = self.row(2, value='  02.500  ', structured_kind='exact', number_text='2.5', **base)
        bound = self.row(3, value='<5.00', structured_kind='bound', comparison_operator='lt',
                         number_text='5', **base)
        profile = {**base, 'rule_set_key': 'hidden_profile:2'}
        interval = self.row(4, value='3-5', structured_kind='range', lower_text='3', upper_text='5', **profile)
        rank = self.row(5, value='2', result_kind='qualitative', structured_kind='ordinal',
                        result_code='private_rank', **profile)
        self.assert_review([[legacy, exact]], [bound, interval, rank])
        for response in self.pages():
            for label in ('No stored structure', 'Exact number', 'Threshold', 'Interval', 'Ordinal category'):
                self.assertContains(response, f'<td>{label}</td>', count=1)
            self.assertContains(response, '>  02.500  </a>')
            self.assertContains(response, '&lt;5.00')
            self.assertContains(response, '<td>Qualitative</td>')
            for secret in ('hidden_profile', 'base:1', 'private_rank'):
                self.assertNotContains(response, secret)

    def test_refused_formats_never_become_points(self):
        cases = [('ambiguous', 'context_required', 'Ambiguous format'),
                 ('unsupported', 'syntax', 'Unsupported format'),
                 ('conflict', 'classification_mismatch', 'Classification or rule conflict')]
        rows = [self.row(day, parser_version=1, rule_set_key='base:1', parse_status=status,
                         parse_reason=reason) for day, (status, reason, _) in enumerate(cases, 1)]
        self.assert_review([], rows)
        for response in self.pages():
            for _, reason, label in cases:
                self.assertContains(response, f'<td>{label}</td>')
                self.assertNotContains(response, reason)

    def test_inconsistent_exact_payload_is_not_promoted(self):
        base = dict(parser_version=1, rule_set_key='base:1', parse_status='parsed', structured_kind='exact')
        wrong = self.row(1, number_text='9', **base)
        noncanonical = self.row(2, number_text='2.0', **base)
        self.assert_review([], [wrong, noncanonical])
        for response in self.pages():
            self.assertContains(response, '<td>Inconsistent structure</td>', count=2)

    def test_stored_exact_cannot_override_raw_grammar_or_bounds(self):
        base = dict(parser_version=1, rule_set_key='base:1', parse_status='parsed', structured_kind='exact')
        localized = self.row(value='۱۲', number_text='12', **base)
        large = self.row(value='1000000000001', number_text='1000000000001', **base)
        reasons = self.assert_review([], [localized, large])
        self.assertTrue(all('plain decimal' in reason for reason in reasons.values()))

    def test_hidden_context_and_escaped_free_text(self):
        self.user.user_permissions.remove(Permission.objects.get(codename='view_labreport'))
        self.row(result_kind='text', value='<em>Recorded</em>', parser_version=1,
                 rule_set_key='base:1', parse_status='parsed', structured_kind='text')
        for response in self.pages():
            self.assertContains(response, '<td>Free text</td>')
            self.assertContains(response, '&lt;em&gt;Recorded&lt;/em&gt;')
            self.assertNotContains(response, 'Synthetic Lab')
            self.assertNotContains(response, 'Sample A')

    def test_same_unit_different_specimens_never_mix(self):
        other = LabReport.objects.create(
            patient=self.patient, specimen='Sample B', laboratory_name='Synthetic Lab',
        )
        a, b = self.row(1), self.row(2, report=other)
        self.assert_review([], [a, b])
        c, d = self.row(3), self.row(4, report=other)
        self.assert_review([[a, c], [b, d]], [])
        history = self.client.get(self.history)
        self.assertEqual([row['result'] for row in history.context['history_rows']], [d, c, b, a])
        self.assertContains(history, 'Sample A')
        self.assertContains(history, 'Sample B')

    def test_matching_reports_can_share_a_plot_even_if_both_ranges_are_blank(self):
        other = LabReport.objects.create(
            patient=self.patient, specimen='Sample A', laboratory_name='Synthetic Lab',
        )
        a = self.row(1, reference_range='', value=' 12.50 ')
        b = self.row(2, report=other, reference_range='', value='-0')
        self.assert_review([[a, b]], [self.row(3)])

    def test_case_and_whitespace_differences_do_not_merge_groups(self):
        a, b = self.row(1), self.row(2)
        omitted = [self.row(3, unit='u'), self.row(4, unit='U '),
                   self.row(5, reference_range='0–10'), self.row(6, reference_range='0-10 ')]
        for specimen, lab in [('Sample A ', 'Synthetic Lab'), ('sample a', 'Synthetic Lab'),
                              ('Sample A', 'Synthetic Lab '), ('Sample A', 'synthetic lab')]:
            report = LabReport.objects.create(
                patient=self.patient, specimen=specimen, laboratory_name=lab,
            )
            omitted.append(self.row(7, report=report))
        self.assert_review([[a, b]], omitted)

    def test_standalone_missing_or_whitespace_only_context_is_isolated(self):
        rows = [self.row(report=None), self.row(2, report=None)]
        for specimen, lab in [('', 'Lab'), (' \t', 'Lab'), ('A', ''), ('A', '  ')]:
            report = LabReport.objects.create(
                patient=self.patient, specimen=specimen, laboratory_name=lab,
            )
            rows.extend([self.row(3, report=report), self.row(4, report=report)])
        reasons = self.assert_review([], rows)
        self.assertTrue(all('specimen or laboratory' in reason for reason in reasons.values()))
        self.assertEqual(len(self.pages()[1].context['sections']), len(rows))

    def test_digits_marked_qualitative_or_text_stay_in_tables(self):
        rows = [self.row(result_kind=kind, value=value)
                for kind in ('qualitative', 'text') for value in ('0', '1')]
        reasons = self.assert_review([], rows)
        for row in rows:
            self.assertIn(row.result_kind, reasons[row.pk])

    def test_unclassified_digits_are_not_promoted_by_catalogue_or_appearance(self):
        unclassified = [self.row(1, result_kind=''), self.row(2, result_kind='')]
        numeric = [self.row(3), self.row(4)]
        reasons = self.assert_review([numeric], unclassified)
        self.assertIn('not classified', reasons[unclassified[0].pk])
        self.assertEqual(LabResult.objects.filter(result_kind='').count(), 2)

    def test_unrecognized_classification_fails_closed(self):
        rows = [self.row(result_kind='unknown'), self.row(2, result_kind='unknown')]
        reasons = self.assert_review([], rows)
        self.assertIn('unsupported classification', reasons[rows[0].pk])

    def test_one_eligible_decimal_plus_exclusions_is_not_a_series(self):
        valid = self.row(1)
        excluded = [self.row(2, value='<0.01'), self.row(3, value='1e3'),
                    self.row(4, value='NaN'), self.row(5, unit=' \t'), self.row(6, unit='')]
        reasons = self.assert_review([], [valid, *excluded])
        self.assertIn('two eligible', reasons[valid.pk])
        self.assertIn('plain decimal', reasons[excluded[0].pk])
        self.assertIn('unit not recorded', reasons[excluded[-1].pk])
        self.assert_review([[valid, self.row(7)]], excluded)
        for response in self.pages():
            self.assertContains(response, '&lt;0.01')

    def test_date_filter_is_applied_before_counting_eligible_points(self):
        self.row(1)
        self.row(2)
        response = self.client.get(self.comparison, {'tests': [self.test.pk], 'start': '2025-01-02'})
        self.assertNotContains(response, '<svg')
        self.assertContains(response, 'two eligible')
        self.assertContains(self.client.get(self.history), '<circle', count=2)

    def test_distinct_catalogue_ids_cannot_supply_each_others_second_point(self):
        other = LabTest.objects.create(code='PLOT2', name=self.test.name)
        self.row(1)
        self.row(2, lab_test=other)
        response = self.client.get(self.comparison, {'tests': [self.test.pk, other.pk]})
        self.assertEqual(len(response.context['sections']), 2)
        self.assertNotContains(response, '<svg')

    def test_bad_report_patient_link_neither_exposes_context_nor_supplies_points(self):
        other = Patient.objects.create(full_name='Synthetic unrelated patient')
        report = LabReport.objects.create(
            patient=other, specimen='PRIVATE SPECIMEN', laboratory_name='PRIVATE LAB',
        )
        # ORM create bypasses clean(): model a legacy inconsistency, not an entry path.
        self.assert_review([], [self.row(report=report), self.row(2, report=report)])
        for response in self.pages():
            self.assertNotContains(response, 'PRIVATE')

    def test_context_output_is_escaped_and_report_labels_require_report_permission(self):
        self.report.specimen = '<script>private-specimen</script>'
        self.report.laboratory_name = 'Sensitive & lab'
        self.report.save()
        self.row(1)
        self.row(2)
        for response in self.pages():
            self.assertContains(response, '&lt;script&gt;private-specimen&lt;/script&gt;')
            self.assertContains(response, 'Sensitive &amp; lab')
            self.assertNotContains(response, '<script>')
        self.user.user_permissions.remove(Permission.objects.get(codename='view_labreport'))
        for response in self.pages():
            self.assertNotContains(response, 'private-specimen')
            self.assertNotContains(response, 'Sensitive')
            self.assertContains(response, '<circle', count=2)

    def test_hidden_labels_still_split_groups_and_stay_out_of_unplotted_rows(self):
        other = LabReport.objects.create(
            patient=self.patient, specimen='Hidden B', laboratory_name='Hidden lab',
        )
        first = [self.row(1), self.row(2)]
        second = [self.row(3, report=other), self.row(4, report=other)]
        omitted = self.row(5, report=other, value='<5')
        self.user.user_permissions.remove(Permission.objects.get(codename='view_labreport'))
        self.assert_review([first, second], [omitted])
        for response in self.pages():
            for label in ('Hidden B', 'Hidden lab', 'Sample A', 'Synthetic Lab'):
                self.assertNotContains(response, label)

    def test_grouping_uses_current_audited_context_not_catalogue_hints(self):
        self.test.input_type = 'text'
        self.test.save(update_fields=['input_type'])
        other = LabReport.objects.create(
            patient=self.patient, specimen='Sample B', laboratory_name='Synthetic Lab',
        )
        a, b = self.row(), self.row(2, report=other)
        self.assert_review([], [a, b])
        editor = get_user_model().objects.create_superuser(username='synthetic-plot-editor')
        correct_record(LabReport, other.pk, 0, {'specimen': 'Sample A'}, 'Synthetic source', editor)
        self.assert_review([[a, b]], [])
        correct_record(LabResult, b.pk, 0, {'result_kind': 'text'}, 'Synthetic source', editor)
        self.assert_review([], [a, b])
        self.assertEqual(RecordAudit.objects.count(), 2)

    def test_same_day_zero_and_signed_decimal_are_individual_points(self):
        a = self.row(value='0')
        b = self.row(value='-.25')
        self.assert_review([[a, b]], [self.row(value='1,5'), self.row(value='١٢')])

    def test_history_query_count_is_independent_of_report_count(self):
        for day in range(1, 9):
            self.row(day, report=LabReport.objects.create(
                patient=self.patient, specimen='A', laboratory_name='Test lab',
            ))
        request = RequestFactory().get(self.history)
        request.user = Mock(is_authenticated=True)
        request.user.has_perms.return_value = True
        # Patient, test, results joined to reports. Authentication is stubbed here.
        with self.assertNumQueries(3):
            response = patient_lab_history(request, self.patient.pk, self.test.pk)
        self.assertContains(response, '<circle', count=8)

    def test_views_do_not_rewrite_source_or_audit_rows(self):
        editor = get_user_model().objects.create_superuser(username='synthetic-plot-creator')
        create_record(LabResult(
            patient=self.patient, lab_test=self.test, report=self.report, test_date=date(2025, 1, 1),
            result_kind='numeric', value=' 12.500 ', unit='U', reference_range='0-10',
        ), editor)
        self.assertEqual(RecordAudit.objects.count(), 1)
        self.row(2, value='+12.')
        self.row(3, result_kind='', value='1')

        def snapshot():
            return [list(model.objects.order_by('pk').values())
                    for model in (LabResult, LabReport, RecordAudit)]

        before = snapshot()
        for response in self.pages():
            self.assertContains(response, ' 12.500 ')
        self.assertEqual(snapshot(), before)
