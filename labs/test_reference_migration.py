"""B3-05: migrate a synthetic 7B.2 database without reinterpreting history."""
import json
from datetime import date
from io import StringIO
from unittest.mock import patch

from django.core.management import call_command
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase
from django.utils import timezone


class ReferenceMigrationTests(TransactionTestCase):
    def test_upgrade_preserves_history_and_inventory(self):
        executor = MigrationExecutor(connection)
        latest = executor.loader.graph.leaf_nodes()
        other = [node for node in latest if node[0] != 'labs']
        previous = [('labs', '0015_unit_review')]
        current = [('labs', '0016_reference_review')]

        def snapshot(apps):
            return {label: list(apps.get_model(label).objects.order_by('pk').values())
                    for label in ('patients.Patient', 'labs.LabTest', 'labs.LabReport',
                                  'labs.LabResult', 'core.RecordAudit')}

        try:
            executor.migrate(previous)
            old = executor.loader.project_state(other + previous).apps
            patient = old.get_model('patients.Patient').objects.create(full_name='Synthetic')
            actor = old.get_model('auth.User').objects.create(username='synthetic_b305')
            test = old.get_model('labs.LabTest').objects.create(code='B305', name='Synthetic test')
            reports = old.get_model('labs.LabReport').objects
            first = reports.create(patient=patient)
            second = reports.create(patient=patient)
            reports.filter(pk=first.pk).update(replaced_by=second)
            for i, (report, raw) in enumerate([(first, ' ۰–۲ '), (second, ' 0-2 '),
                                                (None, ''), (None, 'see note; <4')]):
                fields = dict(parser_version=1, rule_set_key='base:1', parse_status='parsed',
                              structured_kind='exact', number_text='1', result_kind='numeric',
                              unit_review={'synthetic': 'opaque legacy snapshot'}) if i == 1 else {}
                row = old.get_model('labs.LabResult').objects.create(
                    patient=patient, lab_test=test, report=report, test_date=date(2020, 1, i + 1),
                    value=' 1.00 ', unit=' μmol/L ', reference_range=raw, revision=i,
                    voided_at=timezone.now() if i == 3 else None, **fields)
                old.get_model('core.RecordAudit').objects.create(
                    record_type='labs.labresult', record_id=row.pk, revision=i, actor=actor,
                    actor_name=actor.username, action='create', reason='', before={},
                    after={'reference_range': raw, 'value': row.value})
            expected = snapshot(old)
            for item in expected['labs.LabResult']:
                item.update(reference_review=None, laboratory_flag='')
            executor = MigrationExecutor(connection)
            executor.migrate(current)
            new = executor.loader.project_state(other + current).apps
            self.assertEqual(snapshot(new), expected)
            out = StringIO()
            with patch('labs.reference_ranges.parse_reference', side_effect=AssertionError):
                call_command('summarize_references', stdout=out)
            self.assertEqual(json.loads(out.getvalue()), {
                'active': {'total': 2, 'unreviewed': 2},
                'superseded': {'total': 1, 'unreviewed': 1},
                'voided': {'total': 1, 'unreviewed': 1},
            })
            self.assertEqual(snapshot(new), expected)
            with connection.cursor() as cursor:
                cursor.execute('PRAGMA integrity_check')
                self.assertEqual(cursor.fetchall(), [('ok',)])
                cursor.execute('PRAGMA foreign_key_check')
                self.assertEqual(cursor.fetchall(), [])
        finally:
            MigrationExecutor(connection).migrate(latest)
