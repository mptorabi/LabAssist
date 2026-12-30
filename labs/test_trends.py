"""7B.4 acceptance: synthetic records, no installed catalogue required."""
from datetime import date
from io import BytesIO
from time import perf_counter
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from pypdf import PdfReader

from core.audit import create_record
from core.models import RecordAudit
from patients.comparison import comparison_sections
from patients.models import Patient
from .history import build_history
from .models import LabReport, LabResult, LabTest
from .pdf_export import render_report_pdf
from .trends import measurement, trend_source
from .unit_review import CATALOG
from .voiding import void_result


class TrendTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.actor = get_user_model().objects.create_superuser(username='trend-review', password=None)
        cls.patient = Patient.objects.create(full_name='Synthetic trend')
        cls.hgb = LabTest.objects.create(code='CBC_HGB', name=CATALOG['CBC_HGB'].name)
        cls.report = LabReport.objects.create(patient=cls.patient, specimen='Blood', laboratory_name='Site B4')
        cls.history = reverse('patients:lab_history', args=[cls.patient.pk, cls.hgb.pk])
        cls.compare = reverse('patients:comparison', args=[cls.patient.pk])
        cls.pdf = reverse('labs:report_pdf', args=[cls.patient.pk, cls.report.pk])
        cls.params = {'display_unit': 'g_dl', 'tests': [cls.hgb.pk]}

    def setUp(self):
        self.client.force_login(self.actor)

    def row(self, value='142', unit='g/L', day=2, **changes):
        fields = dict(patient=self.patient, report=self.report, lab_test=self.hgb,
                      test_date=date(2024, 1, day), value=value, unit=unit, result_kind='numeric')
        fields.update(changes)
        return create_record(LabResult(**fields), self.actor)

    def pdf_text(self, params=None):
        response = self.client.get(self.pdf, params or {})
        self.assertEqual(response.status_code, 200)
        self.assertIn('no-store', response['Cache-Control'])
        return '\n'.join(page.extract_text() for page in PdfReader(BytesIO(response.content)).pages)

    def test_common_axis_and_provenance(self):
        self.row('13.5', 'g/dL', 1)
        middle = self.row()
        self.row('14.8', 'g/dL', 3)
        before = list(LabResult.objects.order_by('pk').values())
        audits = RecordAudit.objects.count()
        original = self.client.get(self.history)
        self.assertEqual(original.context['history_charts'][0]['count'], 2)
        self.assertNotContains(original, 'HGB-L-DL:1')
        for url in (self.history, self.compare):
            page = self.client.get(url, self.params)
            self.assertContains(page, '14.2 g/dL')
            self.assertContains(page, '142 g/L')
            self.assertContains(page, 'HGB-L-DL:1')
            self.assertNotContains(page, '<polyline')
            sections = [page.context] if url == self.history else page.context['sections']
            chart, = [c for group in sections for c in group['history_charts']]
            self.assertEqual(chart['unit'], 'g/dL')
            self.assertEqual([p['row']['reading'].exact for p in chart['points']], ['13.5', '14.2', '14.8'])
            self.assertEqual(chart['points'][1]['result'].pk, middle.pk)
        self.assertEqual(list(LabResult.objects.order_by('pk').values()), before)
        self.assertEqual(RecordAudit.objects.count(), audits)

    def test_identity_and_context_boundaries(self):
        other = LabTest.objects.create(code='CBC_MCHC', name=CATALOG['CBC_MCHC'].name)
        rows = [self.row(), self.row('14', 'g/dL', lab_test=other), self.row(report=None)]
        for sample, lab in [('Serum', 'Site B4'), ('Blood', 'Site C'), ('', 'Site B4')]:
            report = LabReport.objects.create(patient=self.patient, specimen=sample, laboratory_name=lab)
            rows.append(self.row(report=report))
        groups = comparison_sections(rows, target='g_dl')
        self.assertEqual(len(groups), len(rows))
        self.assertFalse(any(g['history_charts'] for g in groups))
        self.assertFalse(measurement(rows[1], 'g_dl').rule)
        for field, bad in [('unit_review', {}), ('number_text', '99'), ('unit', 'g/dL')]:
            row = self.row()
            setattr(row, field, bad)
            self.assertTrue(measurement(row, 'g_dl').blocked)

    def test_ranges_and_non_points(self):
        rows = [self.row(reference_range='<140', laboratory_flag='L'),
                self.row('143', reference_range='120-160'), self.row('<5'), self.row('1–2'),
                self.row('Negative', result_kind='qualitative')]
        data = build_history(rows, target='g_dl')
        chart, = data['history_charts']
        self.assertEqual(chart['count'], 2)
        self.assertIn('Varies', chart['reference_range'])
        self.assertEqual([p['row']['position'].status for p in chart['points']],
                         ['Above reported range', 'Within reported range'])
        self.assertEqual(len(data['history_rows']), 5)
        for item in data['history_rows'][2:]:
            self.assertTrue(item['reason'])
            self.assertFalse(item['reading'].exact)
        self.assertContains(self.client.get(self.history, self.params), 'Recorded laboratory flag: L')

    def test_converted_axis_does_not_relabel_recorded_range(self):
        rows = [self.row(str(value), day=day, reference_range='120-160')
                for day, value in enumerate((135, 142), 1)]
        chart, = build_history(rows, target='g_dl')['history_charts']
        self.assertEqual(chart['unit'], 'g/dL')
        self.assertEqual(chart['reference_range'],
                         '120-160 (recorded result unit: g/L; range not converted)')

    def test_pdf_scope_and_materialized_render(self):
        earlier = LabReport.objects.create(patient=self.patient, specimen='Blood', laboratory_name='Site B4')
        self.row('135', day=1, report=earlier)
        self.row(reference_range='120-160', laboratory_flag='H')
        original = self.pdf_text()
        for text in ('Recorded value: 142', 'Recorded unit: g/L', 'Recorded laboratory flag: H'):
            self.assertIn(text, original)
        for text in ('14.2 g/dL', 'Reference position:', 'HGB-L-DL:1'):
            self.assertNotIn(text, original)

        def inspect(report, results, history, *args, **kwargs):
            self.assertEqual((len(results), len(history)), (1, 1))
            with self.assertNumQueries(0):
                return render_report_pdf(report, results, history, *args, **kwargs)

        with patch('labs.pdf_views.render_report_pdf', side_effect=inspect) as renderer:
            calculated = self.pdf_text(self.params)
            renderer.assert_called_once()
        self.assertIn('13.5 g/dL', calculated)
        for text in ('14.2 g/dL', 'HGB-L-DL:1', 'Within reported range', 'Recorded laboratory flag: H'):
            self.assertIn(text, calculated)
            for url in (self.history, self.compare):
                self.assertContains(self.client.get(url, self.params), text)

    def test_retired_and_inconsistent_links(self):
        old = LabReport.objects.create(patient=self.patient, specimen='Blood', laboratory_name='Site B4')
        self.row('111', day=1, report=old)
        successor = LabReport.objects.create(patient=self.patient)
        LabReport.objects.filter(pk=old.pk).update(replaced_by=successor)
        voided = self.row('112', day=1, report=None)
        void_result(actor=self.actor, patient_pk=self.patient.pk, result_pk=voided.pk,
                    revision=0, reason='Synthetic duplicate')
        self.row()
        foreign = Patient.objects.create(full_name='Private name')
        link = LabReport.objects.create(patient=foreign, laboratory_name='Private site', specimen='Private sample')
        bad = self.row('113', day=1, report=None)
        LabResult.objects.filter(pk=bad.pk).update(report=link)
        for url in (self.history, self.compare):
            page = self.client.get(url, self.params)
            self.assertContains(page, 'Inactive or inconsistent record.')
            self.assertNotContains(page, 'Private')
            self.assertNotContains(page, '<circle')
            sections = [page.context] if url == self.history else page.context['sections']
            self.assertCountEqual([r['result'].value for s in sections for r in s['history_rows']], ['142', '113'])
        self.assertIn('Showing 0 of 0', self.pdf_text(self.params))
        for report in (old, link):
            url = reverse('labs:report_pdf', args=[report.patient_id, report.pk])
            self.assertEqual(self.client.get(url, self.params).status_code, 409)

    def test_access_and_bad_units(self):
        self.row(reference_range='specimen=Blood: <160')
        for bad in ('unknown', ['g_dl', 'g_dl'], ['g_dl', 'g_l']):
            params = dict(self.params, display_unit=bad)
            for url in (self.history, self.pdf):
                self.assertEqual(self.client.get(url, params).status_code, 400)
            page = self.client.get(self.compare, params)
            self.assertIn('display_unit', page.context['form'].errors)
            self.assertFalse(page.context['sections'])
        user = get_user_model().objects.create_user(username='limited')
        self.client.force_login(user)
        for url in (self.history, self.compare, self.pdf):
            self.assertEqual(self.client.get(url, self.params).status_code, 403)
        user.user_permissions.set(Permission.objects.filter(codename__in=['view_patient', 'view_labresult']))
        for url in (self.history, self.compare):
            page = self.client.get(url, self.params)
            self.assertNotContains(page, 'Site B4')
            self.assertContains(page, 'Insufficient context')
            self.assertIn('no-store', page['Cache-Control'])
        self.assertEqual(self.client.get(self.pdf, self.params).status_code, 403)

    def test_query_growth(self):
        baseline = {}
        previous = 0
        for size in (10, 200):
            for i in range(previous, size):
                self.row(str(130 + i % 20), day=1 + i % 28, reference_range='120-160')
            previous = size
            with self.assertNumQueries(1):
                rows = list(trend_source(self.patient.lab_results))
            with self.assertNumQueries(0):
                self.assertEqual(build_history(rows, target='g_dl')['history_charts'][0]['count'], size)
            for label, url in [('history', self.history), ('comparison', self.compare)]:
                start = perf_counter()
                with CaptureQueriesContext(connection) as captured:
                    page = self.client.get(url, self.params)
                elapsed = (perf_counter() - start) * 1000
                self.assertContains(page, '<circle', count=size)
                print(f'B4-06 {label} rows={size} queries={len(captured)} elapsed_ms={elapsed:.2f}')
                self.assertEqual(len(captured), baseline.setdefault(label, len(captured)))
