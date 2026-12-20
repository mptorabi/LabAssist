"""6C.6: synthetic permission boundaries, independent of policy constants."""
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.exceptions import PermissionDenied
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from labs.models import LabReport, LabResult, LabTest
from patients.models import Patient
from .audit import correct_record, create_record
from .models import RecordAudit


class ClinicalAccessTests(TestCase):
    P = ('view_patient',)
    R = (*P, 'view_labresult')
    FULL = (*R, 'view_labreport')
    AUDIT = 'view_recordaudit'

    @classmethod
    def setUpTestData(cls):
        cls.reader = get_user_model().objects.create_user('synthetic-reader')
        actor = get_user_model().objects.create_superuser('private-actor-66')
        cls.patient = create_record(Patient(full_name='Private old name 66'), actor)
        correct_record(Patient, cls.patient.pk, 0, {'full_name': 'Current synthetic name'},
                       'Private reason 66', actor)
        cls.patient.refresh_from_db()
        cls.other = Patient.objects.create(full_name='Other synthetic patient')
        cls.report = create_record(LabReport(patient=cls.patient, report_number='SYN-66'), actor)
        test = LabTest.objects.create(code='SYN66', name='Synthetic 66')
        cls.linked, cls.single = [create_record(LabResult(
            patient=cls.patient, report=report, lab_test=test, test_date=timezone.localdate(),
            value=value, unit=''), actor) for report, value in ((cls.report, '77'), (None, '88'))]
        pk = cls.patient.pk
        cls.patient_url = reverse('patients:corrections', args=[pk])
        cls.report_url = reverse('labs:report_corrections', args=[pk, cls.report.pk])
        cls.linked_url = reverse('labs:result_corrections', args=[pk, cls.linked.pk])
        cls.single_url = reverse('labs:result_corrections', args=[pk, cls.single.pk])
        cls.urls = (cls.patient_url, cls.report_url, cls.linked_url, cls.single_url)

    def grant(self, *codes, staff=False):
        self.reader.is_staff = staff
        self.reader.save(update_fields=['is_staff'])
        self.reader.user_permissions.set([Permission.objects.get(codename=c) for c in codes])
        self.client.force_login(self.reader)

    def restricted(self, response):
        self.assertContains(response, 'Audit details are restricted')
        self.assertIsNone(response.context['history'])
        for text in ('private-actor-66', 'Private old name 66', 'Private reason 66',
                     'Created by:', 'Before / after'):
            self.assertNotContains(response, text)

    def test_anonymous_redirects(self):
        for url in self.urls:
            self.assertEqual(self.client.get(url).status_code, 302)

    def test_audit_alone_cannot_open_records(self):
        self.grant(self.AUDIT)
        for url in self.urls:
            self.assertEqual(self.client.get(url).status_code, 403)

    def test_reader_never_fetches_events_even_with_page_parameter(self):
        self.grant(*self.FULL)
        with patch.object(RecordAudit.objects, 'filter', side_effect=AssertionError):
            for url in self.urls:
                self.restricted(self.client.get(url, {'page': '1'}))

    def test_group_reviewer_can_read_but_not_post(self):
        group = Group.objects.create(name='Synthetic history readers')
        group.permissions.add(Permission.objects.get(codename=self.AUDIT))
        self.reader.groups.add(group)
        self.grant(*self.FULL)
        for url in self.urls:
            page = self.client.get(url)
            self.assertContains(page, 'private-actor-66')
            self.assertNotContains(page, 'Save correction and reason')
            self.assertEqual(self.client.post(url, {}).status_code, 403)
        self.assertContains(self.client.get(self.patient_url), 'Private old name 66')

    def test_linked_result_requires_report_read_for_history(self):
        self.grant(*self.R, self.AUDIT)
        self.restricted(self.client.get(self.linked_url))
        self.assertContains(self.client.get(self.single_url), 'private-actor-66')
        self.assertEqual(self.client.get(self.report_url).status_code, 403)

    def test_revocation_applies_on_next_request(self):
        self.grant(*self.P, self.AUDIT)
        self.assertContains(self.client.get(self.patient_url), 'Private reason 66')
        self.reader.user_permissions.remove(Permission.objects.get(codename=self.AUDIT))
        self.restricted(self.client.get(self.patient_url))

    def test_editor_without_review_can_correct_and_is_audited(self):
        self.grant(*self.P, 'change_patient')
        response = self.client.post(self.patient_url, {
            'full_name': 'New synthetic name', 'sex_assigned_at_birth': 'unknown',
            'revision': 1, 'reason': 'Synthetic correction', 'date_of_birth': '',
        })
        self.assertEqual(response.status_code, 302)
        event = RecordAudit.objects.get(record_type='patients.patient', record_id=self.patient.pk,
                                        revision=2)
        self.assertEqual(event.actor, self.reader)
        self.assertEqual(event.after['full_name'], 'New synthetic name')
        self.restricted(self.client.get(self.patient_url))

    def test_post_denied_before_missing_object_lookup(self):
        self.grant(*self.P)
        url = reverse('patients:corrections', args=[self.other.pk + 1000])
        self.assertEqual(self.client.post(url, {}).status_code, 403)

    def test_wrong_patient_scope_even_for_reviewer(self):
        self.grant(*self.FULL, self.AUDIT)
        for route, obj in [('result_corrections', self.linked), ('report_corrections', self.report)]:
            url = reverse('labs:' + route, args=[self.other.pk, obj.pk])
            self.assertEqual(self.client.get(url).status_code, 404)

    def test_service_rejects_add_without_read(self):
        self.grant('add_patient')
        with self.assertRaises(PermissionDenied):
            create_record(Patient(full_name='Denied'), self.reader)
        self.assertFalse(Patient.objects.filter(full_name='Denied').exists())

    def test_report_service_requires_result_entry(self):
        self.grant(*self.FULL, 'add_labreport')
        with self.assertRaises(PermissionDenied):
            create_record(LabReport(patient=self.patient), self.reader)

    def test_service_rejects_change_without_patient_scope(self):
        self.grant('view_labresult', 'change_labresult', self.AUDIT)
        count = RecordAudit.objects.count()
        with self.assertRaises(PermissionDenied):
            correct_record(LabResult, self.single.pk, 0, {'value': 'Denied'}, 'Synthetic', self.reader)
        self.single.refresh_from_db()
        self.assertEqual(self.single.revision, 0)
        self.assertEqual(RecordAudit.objects.count(), count)

    def test_staff_change_does_not_imply_clinical_admin_read(self):
        self.grant(*self.FULL, 'change_patient', 'change_labresult', staff=True)
        for prefix, obj in [('patients_patient', self.patient), ('labs_labresult', self.linked)]:
            for suffix, args in [('changelist', []), ('change', [obj.pk]), ('history', [obj.pk])]:
                url = reverse(f'admin:{prefix}_{suffix}', args=args)
                self.assertEqual(self.client.get(url).status_code, 403)

    def test_staff_scope_and_view_only(self):
        self.grant(*self.R, self.AUDIT, staff=True)
        url = reverse('admin:labs_labresult_change', args=[self.single.pk])
        self.assertEqual(self.client.get(url).status_code, 403)
        self.grant(*self.FULL, self.AUDIT, 'change_labresult', staff=True)
        self.assertEqual(self.client.get(url).status_code, 200)
        self.assertEqual(self.client.post(url, {}).status_code, 403)

    def test_mixed_patient_report_fails_closed(self):
        self.grant(*self.FULL)
        LabResult.objects.filter(pk=self.linked.pk).update(patient=self.other, value='Hidden66')
        url = reverse('labs:report_detail', args=[self.patient.pk, self.report.pk])
        self.assertNotContains(self.client.get(url), 'Hidden66', status_code=409)

    def test_clinical_html_is_not_cacheable(self):
        self.grant(*self.FULL, self.AUDIT)
        pk = self.patient.pk
        for url in (*self.urls, reverse('patients:list'), reverse('patients:detail', args=[pk]),
                    reverse('patients:comparison', args=[pk]),
                    reverse('patients:lab_history', args=[pk, self.single.lab_test_id]),
                    reverse('labs:result_report', args=[pk, self.single.pk]),
                    reverse('labs:report_list', args=[pk]),
                    reverse('labs:report_detail', args=[pk, self.report.pk])):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                self.assertIn('no-store', response['Cache-Control'])
