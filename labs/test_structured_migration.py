"""Rehearse migration on synthetic records in Django's disposable SQLite DB."""
from datetime import date

from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase
from django.utils import timezone

from .structured_schema_v1 import FIELDS


class StructuredMigrationTests(TransactionTestCase):
    def test_legacy_upgrade(self):
        executor = MigrationExecutor(connection)
        latest = executor.loader.graph.leaf_nodes()
        other = [target for target in latest if target[0] != 'labs']
        previous = [('labs', '0013_report_replacement')]
        current = [('labs', '0014_structured_result_storage')]
        try:
            executor.migrate(previous)
            old = executor.loader.project_state(other + previous).apps
            patient = old.get_model('patients', 'Patient').objects.create(
                full_name='Synthetic migration', date_of_birth=date(1990, 1, 1))
            test = old.get_model('labs', 'LabTest').objects.create(code='MIG72', name='Synthetic')
            report = old.get_model('labs', 'LabReport').objects.create(
                patient=patient, report_number='SYN72')
            user = old.get_model('auth', 'User').objects.create(username='synthetic_migration')
            Result = old.get_model('labs', 'LabResult')
            Audit = old.get_model('core', 'RecordAudit')
            for index, (raw, kind) in enumerate([
                ('  <0.0100 ', 'numeric'), ('Negative', 'qualitative'), ('۱۲.۳۰', ''),
                ('  A:1; A:2  ', 'text'),
            ]):
                result = Result.objects.create(
                    patient=patient, lab_test=test, report=report if index in (0, 3) else None,
                    value=raw, result_kind=kind, test_date=date(2020, 1, index + 1),
                    notes='Synthetic', revision=index, created_by=user if index == 0 else None,
                    voided_at=timezone.now() if index == 1 else None)
                if index == 0:
                    Audit.objects.create(record_type='labs.labresult', record_id=result.pk,
                                         actor=user, actor_name=user.username, action='create',
                                         reason='', before={}, after={'value': raw, 'result_kind': kind},
                                         revision=0)
            before = list(Result.objects.order_by('pk').values())
            reports = list(type(report).objects.order_by('pk').values())
            history = list(Audit.objects.order_by('pk').values())
            executor = MigrationExecutor(connection)
            executor.migrate(current)
            new = executor.loader.project_state(other + current).apps
            upgraded = new.get_model('labs', 'LabResult')
            self.assertEqual(list(upgraded.objects.order_by('pk').values()),
                             [{**row, **dict.fromkeys(FIELDS)} for row in before])
            self.assertEqual(list(new.get_model('core', 'RecordAudit').objects.order_by('pk').values()),
                             history)
            self.assertEqual(list(new.get_model('labs', 'LabReport').objects.order_by('pk').values()),
                             reports)
            # Check the historical schema, not the application's current model.
            linked = upgraded.objects.filter(report_id=report.pk).order_by('pk')
            self.assertEqual(list(linked.values_list('value', flat=True)),
                             ['  <0.0100 ', '  A:1; A:2  '])
            self.assertEqual(upgraded.objects.filter(voided_at__isnull=False).count(), 1)
            with connection.cursor() as cursor:
                cursor.execute('PRAGMA integrity_check')
                self.assertEqual(cursor.fetchall(), [('ok',)])
                cursor.execute('PRAGMA foreign_key_check')
                self.assertEqual(cursor.fetchall(), [])
        finally:
            MigrationExecutor(connection).migrate(latest)
