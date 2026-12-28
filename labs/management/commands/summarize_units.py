"""Local operators only. Never emit row data, identifiers or free text."""
import json
from collections import Counter

from django.core.management.base import BaseCommand

from labs.models import LabResult
from labs.unit_review import COVERAGE, stored_review


class Command(BaseCommand):
    help = 'Count bundled unit policies and stored assessments only. No reprocessing or writes.'

    def handle(self, *args, **options):
        totals = {'catalogue': Counter(policy for policy, _ in COVERAGE.values()),
                  'active': Counter(total=0), 'voided': Counter(total=0)}
        rows = LabResult.objects.order_by().values_list('voided_at', 'unit', 'lab_test_id', 'unit_review')
        for retired, raw, test_id, data in rows.iterator(chunk_size=500):
            group = totals['voided' if retired else 'active']
            group['total'] += 1
            review = stored_review(raw, test_id, data)
            if review is None:
                group['unreviewed'] += 1
            elif review.get('invalid'):
                group['invalid'] += 1
            else:
                group['identity_' + review['status']] += 1
                group['fit_' + review['fit']] += 1
        self.stdout.write(json.dumps(totals, sort_keys=True))
