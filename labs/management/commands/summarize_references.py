"""Local aggregate inventory. Never output raw text, identifiers or individual decisions."""
import json
from collections import Counter

from django.core.management.base import BaseCommand

from labs.models import LabResult
from labs.reference_ranges import matches_reference


class Command(BaseCommand):
    help = 'Count reference snapshots and inconsistencies. No backfill or patient evaluation.'

    def handle(self, *args, **options):
        counts = {k: Counter(total=0) for k in ('active', 'voided', 'superseded')}
        rows = LabResult.objects.order_by().values_list(
            'voided_at', 'report__replaced_by_id', 'reference_range', 'reference_review', 'laboratory_flag')
        for voided, replaced, raw, review, flag in rows.iterator(chunk_size=500):
            group = counts['voided' if voided else 'superseded' if replaced else 'active']
            group['total'] += 1
            if flag.strip():
                group['flag_present'] += 1
            if review is None:
                group['unreviewed'] += 1
            elif not matches_reference(raw, review):
                group['inconsistent'] += 1
            else:
                group[review['status']] += 1
                if any(part.get('conditions') for part in review['ranges']):
                    group['conditional'] += 1
        self.stdout.write(json.dumps(counts, sort_keys=True))
