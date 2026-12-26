"""Local CLI for the aggregate storage inventory."""
import json

from django.core.management.base import BaseCommand

from labs.result_structure_inventory import summarize_result_structure


class Command(BaseCommand):
    help = 'Read-only V1 counts for active and voided results. No source parsing or identifiers.'
    requires_system_checks = []

    def add_arguments(self, parser):
        parser.add_argument('--by-reason', action='store_true',
                            help='Include counts by validated V1 reason within each non-success status.')

    def handle(self, **options):
        groups = summarize_result_structure(by_reason=options['by_reason'])
        self.stdout.write(json.dumps(groups, sort_keys=True))
