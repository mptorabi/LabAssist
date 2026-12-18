from django.core.management.base import BaseCommand
from django.db.models import F, Q
from django.utils import timezone
from patients.models import Patient, CONTEXT
from labs.models import LabReport, LabResult


class Command(BaseCommand):
    help = 'Count date conflicts excluding voided results. Read-only; no identifiers or source values.'
    requires_system_checks = []

    def handle(self, **options):
        today = timezone.localdate()
        patients = Q(date_of_birth__gt=today)
        for value, day in CONTEXT:
            patients |= Q(**{day + '__lt': F('date_of_birth')}) | Q(**{day + '__gt': today})
            missing = Q(**{value + '__isnull': True})
            if value in ('medications', 'underlying_conditions'):
                missing |= Q(**{value + '__regex': r'^\s*$'})
            patients |= Q(**{day + '__isnull': False}) & missing
        reports = Q(replaced_by__isnull=True) & (
            Q(report_date__gt=today) | Q(report_date__lt=F('patient__date_of_birth'))
        )
        results = Q(voided_at__isnull=True) & (Q(test_date__gt=today) | Q(test_date__lt=F('patient__date_of_birth'))
                   | Q(test_date__gt=F('report__report_date')))
        for model, condition in ((Patient, patients), (LabReport, reports), (LabResult, results)):
            self.stdout.write(f'{model.__name__}: {model.objects.filter(condition).count()}')
