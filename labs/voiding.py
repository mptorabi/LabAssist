"""One-way, patient-scoped voiding of a single recorded result."""
from django import forms
from django.contrib.auth.decorators import login_required, permission_required
from django.core import signing
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db import OperationalError, transaction
from django.db.models import F
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods

from core.audit import StaleRecord, log, snapshot
from patients.models import Patient
from .models import LabResult

READ = ('patients.view_patient', 'labs.view_labresult')
VOID = (*READ, 'labs.void_labresult')
STALE = 'Result changed or already voided. Reload the result and review its history.'


class VoidForm(forms.Form):
    proof = forms.CharField(widget=forms.HiddenInput, max_length=256)
    reason = forms.CharField(max_length=1000, widget=forms.Textarea(attrs={'rows': 3}),
                             help_text='Explain why this record must not be used. This reason is audited.')
    confirm = forms.BooleanField(label='I checked the patient and result and understand this cannot be undone.')


def void_result(*, actor, patient_pk, result_pk, revision, reason):
    if not actor.is_authenticated or not actor.has_perms(VOID):
        raise PermissionDenied
    reason = VoidForm.base_fields['reason'].clean(reason)
    # Claim the revision with the first write, including on SQLite. No clinical
    # validation or rewriting of source fields, even for legacy date conflicts.
    with transaction.atomic():
        target = LabResult.objects.active().filter(
            patient_id=patient_pk, pk=result_pk, revision=revision,
        )
        if target.update(revision=F('revision') + 1) != 1:
            raise StaleRecord(STALE)
        result = LabResult.objects.get(pk=result_pk)
        before = snapshot(result)
        result.voided_at = result.updated_at = timezone.now()
        result.save(update_fields=['voided_at', 'updated_at'])
        log(result, actor, 'void', reason, before)
    return result


@never_cache
@login_required
@permission_required(VOID, raise_exception=True)
@require_http_methods(['GET', 'POST'])
def result_void(request, patient_pk, result_pk):
    result = get_object_or_404(LabResult.objects.select_related('patient', 'lab_test'),
                               patient_id=patient_pk, pk=result_pk)
    signer = signing.TimestampSigner(salt='labs.void.v1')
    identity = f'{request.user.pk}:{patient_pk}:{result_pk}:{result.revision}'
    form = VoidForm(request.POST if request.method == 'POST' else None,
                    initial={'proof': signer.sign(identity)})
    error, status = '', 200
    if result.voided_at:
        error, status = STALE, 409
    elif request.method == 'POST' and form.is_valid():
        try:
            if any(len(request.POST.getlist(k)) != 1 for k in form.fields):
                raise signing.BadSignature
            if request.POST.getlist('confirm') != ['on']:
                raise ValidationError('Check the confirmation box to proceed.')
            if signer.unsign(form.cleaned_data['proof'], max_age=1800) != identity:
                raise StaleRecord(STALE)
            void_result(actor=request.user, patient_pk=patient_pk, result_pk=result_pk,
                        revision=result.revision, reason=form.cleaned_data['reason'])
        except signing.BadSignature:
            error, status = 'Invalid or expired confirmation. Reopen the result.', 409
        except StaleRecord:
            error, status = STALE, 409
        except ValidationError as exc:
            form.add_error(None, exc)
        except OperationalError:
            error, status = 'Database unavailable. Check history before retrying.', 503
        else:
            return redirect('labs:result_report', patient_pk=patient_pk, result_pk=result_pk)
    return render(request, 'labs/result_void.html', {
        'result': result, 'form': form, 'error': error,
    }, status=status)


@never_cache
@login_required
@permission_required(READ, raise_exception=True)
@require_GET
def voided_results(request, patient_pk):
    patient = get_object_or_404(Patient, pk=patient_pk)
    rows = patient.lab_results.voided().select_related('lab_test').order_by('-voided_at', '-pk')
    return render(request, 'labs/voided_results.html', {
        'patient': patient, 'page_obj': Paginator(rows, 20).get_page(request.GET.get('page')),
    })
