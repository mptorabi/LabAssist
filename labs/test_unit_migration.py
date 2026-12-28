"""B1-05: exercise the 7A.8 boundary on a disposable synthetic database."""
import json
from datetime import date
from io import StringIO
from unittest.mock import patch

from django.core.management import call_command
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase
from django.utils import timezone


class UnitMigrationTests(TransactionTestCase):
    def test_upgrade_and_inventory_preserve_source(self):
        executor = MigrationExecutor(connection)
        latest = executor.loader.graph.leaf_nodes()
        other = [node for node in latest if node[0] != 'labs']
        previous = [('labs', '0014_structured_result_storage')]
        current = [('labs', '0015_unit_review')]

        def snapshot(apps):
            return {label: list(apps.get_model(label).objects.order_by('pk').values())
                    for label in ('patients.Patient', 'labs.LabTest', 'labs.LabReport',
                                  'labs.LabResult', 'core.RecordAudit')}

        try:
            executor.migrate(previous)
            old = executor.loader.project_state(other + previous).apps
            patient = old.get_model('patients.Patient').objects.create(full_name='Synthetic')
            test = old.get_model('labs.LabTest').objects.create(code='B105', name='Synthetic test')
            report = old.get_model('labs.LabReport').objects.create(patient=patient, report_number='SYN')
            actor = old.get_model('auth.User').objects.create(username='synthetic_b105')
            for i, unit in enumerate((' μmol/L ', 'U', 'local text', '')):
                fields = dict(parser_version=1, rule_set_key='base:1', parse_status='parsed',
                              structured_kind='exact', number_text='1') if i == 0 else {}
                row = old.get_model('labs.LabResult').objects.create(
                    patient=patient, lab_test=test, report=report if i < 2 else None,
                    unit=unit, value=' 1.00 ', test_date=date(2020, 1, i + 1),
                    result_kind='numeric' if fields else '', reference_range=' 0-2 ',
                    revision=i, voided_at=timezone.now() if i == 1 else None, **fields)
                old.get_model('core.RecordAudit').objects.create(
                    record_type='labs.labresult', record_id=row.pk, revision=i, actor=actor,
                    actor_name=actor.username, action='create', before={}, after={'unit': unit}, reason='')
            expected = snapshot(old)
            for item in expected['labs.LabResult']:
                item['unit_review'] = None
            executor = MigrationExecutor(connection)
            executor.migrate(current)
            new = executor.loader.project_state(other + current).apps
            self.assertEqual(snapshot(new), expected)
            out = StringIO()
            with patch('labs.unit_review.resolve', side_effect=AssertionError):
                call_command('summarize_units', stdout=out)
            counts = json.loads(out.getvalue())
            self.assertEqual(counts['active'], {'total': 3, 'unreviewed': 3})
            self.assertEqual(counts['voided'], {'total': 1, 'unreviewed': 1})
            self.assertEqual(snapshot(new), expected)
            with connection.cursor() as cursor:
                cursor.execute('PRAGMA integrity_check')
                self.assertEqual(cursor.fetchall(), [('ok',)])
                cursor.execute('PRAGMA foreign_key_check')
                self.assertEqual(cursor.fetchall(), [])
        finally:
            MigrationExecutor(connection).migrate(latest)
