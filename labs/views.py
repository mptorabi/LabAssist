from django.views.decorators.cache import never_cache
from core.access import CREATE, RESULT_READ
from core.audit import create_record
from django.core.exceptions import ValidationError
from django.contrib.auth.decorators import login_required, permission_required
from django.shortcuts import get_object_or_404, redirect, render

from patients.models import Patient

from .entry_preview import entry_preview
from .forms import LabResultForm
from .entry_catalog import entry_catalog
from .models import LabResult
from .reference_evaluation import evaluate
from .unit_conversion import conversion_preview
from .submissions import (ReviewRequired, SubmissionConflict, form_token,
                          require_confirmation, structure_proof, submit_once)


@never_cache
@login_required
@permission_required(CREATE['labs.labresult'], raise_exception=True)
def lab_result_create(request, patient_pk):
    patient = get_object_or_404(Patient, pk=patient_pk)

    token = form_token(request, patient, "result")
    conflict = ""
    proof = ''
    preview = None
    if request.method == "POST":
        form = LabResultForm(request.POST, instance=LabResult(patient=patient))

        actions = request.POST.getlist('action') or ['save']  # Legacy direct submissions.
        valid = form.is_valid()
        if actions == ['preview'] and valid:
            proof = structure_proof(token, [form.cleaned_data], patient=patient)
            preview = entry_preview(form.cleaned_data, patient)
        elif len(actions) != 1 or actions[0] not in ('preview', 'edit', 'save', 'confirm'):
            form.add_error(None, 'Choose one available action. Nothing was saved.')
        elif actions[0] in ('save', 'confirm') and valid:
            try:
                with submit_once(token, request.user, patient, "result"):
                    proof = structure_proof(token, [form.cleaned_data], patient=patient)
                    require_confirmation(request.POST, proof)
                    create_record(form.save(commit=False), request.user)
            except ReviewRequired:
                preview = entry_preview(form.cleaned_data, patient)
                form.add_error(None, 'Review changed or expired. Check the result and confirm again.')
            except SubmissionConflict as exc:
                conflict = str(exc)
            except ValidationError as exc:
                if set(getattr(exc, 'error_dict', {})) != {'test_date'}:
                    raise
                form.add_error(None, exc)
            else:
                return redirect("patients:detail", pk=patient.pk)
    else:
        form = LabResultForm()

    test_search_data = entry_catalog()

    return render(
        request,
        "labs/lab_result_form.html",
        {
            "patient": patient,
            "review_proof": proof,
            "preview": preview,
            "form": form,
            "submission_token": token,
            "submission_conflict": conflict,
            "test_search_data": test_search_data,
        },
        status=409 if conflict else 200,
    )


@never_cache
@login_required
@permission_required(RESULT_READ, raise_exception=True)
def lab_result_report(request, patient_pk, result_pk):
    result = get_object_or_404(
        LabResult.objects.select_related("patient", "lab_test", "report"),
        pk=result_pk,
        patient_id=patient_pk,
    )

    return render(
        request,
        "labs/lab_result_report.html",
        {
            "patient": result.patient,
            "result": result,
            "position": evaluate(result, report_access=request.user.has_perm('labs.view_labreport')),
            "conversion": conversion_preview(result, request.GET.getlist('target')),
        },
    )