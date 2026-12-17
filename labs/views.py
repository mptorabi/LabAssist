from core.audit import create_record
from django.core.exceptions import ValidationError
from django.contrib.auth.decorators import login_required, permission_required
from django.shortcuts import get_object_or_404, redirect, render

from patients.models import Patient

from .forms import LabResultForm
from .entry_catalog import entry_catalog
from .models import LabResult


@login_required
@permission_required(
    (
        "patients.view_patient",
        "labs.view_labresult",
        "labs.add_labresult",
    ),
    raise_exception=True,
)
def lab_result_create(request, patient_pk):
    patient = get_object_or_404(Patient, pk=patient_pk)

    if request.method == "POST":
        form = LabResultForm(request.POST, instance=LabResult(patient=patient))

        if form.is_valid():
            try:
                create_record(form.save(commit=False), request.user)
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
            "form": form,
            "test_search_data": test_search_data,
        },
    )


@login_required
@permission_required(
    (
        "patients.view_patient",
        "labs.view_labresult",
    ),
    raise_exception=True,
)
def lab_result_report(request, patient_pk, result_pk):
    result = get_object_or_404(
        LabResult.objects.select_related("patient", "lab_test"),
        pk=result_pk,
        patient_id=patient_pk,
    )

    return render(
        request,
        "labs/lab_result_report.html",
        {
            "patient": result.patient,
            "result": result,
        },
    )