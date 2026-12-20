"""Replace a report inside the entry receipt's transaction, never as a later cleanup."""
from hashlib import sha256

from django import forms
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import F
from django.utils import timezone

from core.audit import StaleRecord, log, snapshot
from .models import LabReport
from .submissions import SubmissionConflict
from .voiding import VOID, void_result

PERMISSIONS = (*VOID, 'labs.view_labreport', 'labs.add_labreport', 'labs.add_labresult',
               'labs.replace_labreport')
CONFLICT = 'The source changed, was replaced or has inconsistent links. Reopen its history before retrying.'


class ReplacementForm(forms.Form):
    reason = forms.CharField(max_length=1000, label='Reason for replacement (audited)',
                             widget=forms.Textarea(attrs={'rows': 3}))


def source_state(report, patient):
    """Bind the signed entry nonce to the reviewed versions, including already voided rows."""
    if report.replaced_by_id or report.patient_id != patient.pk or report.has_foreign_replacement:
        raise SubmissionConflict(CONFLICT)
    rows = list(report.results.select_related('lab_test').order_by('pk'))
    if any(row.patient_id != patient.pk for row in rows):
        raise SubmissionConflict(CONFLICT)
    state = (patient.revision, report.pk, report.revision,
             [(row.pk, row.revision, row.voided_at is not None) for row in rows])
    kind = 'replace:' + sha256(repr(state).encode('ascii')).hexdigest()
    return kind, [row for row in rows if row.voided_at is None]


@transaction.atomic
def retire_source(*, source, successor, patient, actor, kind, reason):
    """Called only inside submit_once after creating the new report and all its rows."""
    if not actor.has_perms(PERMISSIONS):
        raise PermissionDenied
    reason = ReplacementForm.base_fields['reason'].clean(reason)
    if (successor.patient_id != patient.pk or successor.pk <= source.pk
            or successor.replaced_by_id or not successor.results.active().filter(patient=patient).exists()
            or successor.results.exclude(patient=patient).exists()):
        raise SubmissionConflict(CONFLICT)
    target = LabReport.objects.filter(pk=source.pk, patient=patient, revision=source.revision,
                                      replaced_by__isnull=True)
    # The receipt INSERT already serializes writers on SQLite. Re-read the entire
    # source after claiming it; a correction to any child invalidates this save.
    if target.update(revision=F('revision') + 1) != 1:
        raise SubmissionConflict(CONFLICT)
    patient.refresh_from_db(fields=['revision'])
    # Discard any reverse one-to-one cache populated before the write lock.
    # Keep the pre-claim revision for comparison with the reviewed state.
    reviewed_revision = source.revision
    source.refresh_from_db()
    source.revision = reviewed_revision
    current, active = source_state(source, patient)
    if current != kind:
        raise SubmissionConflict(CONFLICT)
    for row in active:
        try:
            void_result(actor=actor, patient_pk=patient.pk, result_pk=row.pk,
                        revision=row.revision, reason=reason)
        except StaleRecord as exc:
            raise SubmissionConflict(CONFLICT) from exc
    before = snapshot(source)
    source.revision += 1
    source.replaced_by = successor
    source.updated_at = timezone.now()
    source.save(update_fields=['replaced_by', 'updated_at'])
    log(source, actor, 'replace', reason, before)
