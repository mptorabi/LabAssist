from django.core.paginator import Paginator
from django.db.models import Q
from core.search import search_query
from django.views.decorators.cache import never_cache
from core.access import CREATE, PATIENT_READ, RESULT_READ
from core.audit import create_record
from django.contrib.auth.decorators import login_required, permission_required
from django.shortcuts import get_object_or_404, redirect, render
from .forms import PatientForm
from labs.models import LabTest
from django.http import HttpResponseBadRequest
from labs.trends import UNIT_OPTIONS, requested_unit, trend_source
from labs.history import build_history
from .models import Patient


@never_cache
@login_required
@permission_required(RESULT_READ, raise_exception=True)
def patient_lab_history(request, pk, lab_test_pk):
    patient = get_object_or_404(Patient, pk=pk)
    lab_test = get_object_or_404(LabTest, pk=lab_test_pk)

    try:
        target = requested_unit(request.GET)
    except ValueError as error:
        return HttpResponseBadRequest(str(error))
    lab_results = (
        trend_source(patient.lab_results)
        .filter(lab_test=lab_test)
        .order_by("-test_date", "-created_at", "-pk")
    )

    has_voided = not lab_results and patient.lab_results.voided().filter(lab_test=lab_test).exists()
    return render(
        request,
        "patients/patient_lab_history.html",
        {
            "has_voided": has_voided,
            "patient": patient,
            "lab_test": lab_test,
            "lab_results": lab_results,
            'unit_options': UNIT_OPTIONS, 'display_unit': target,
            **build_history(
                lab_results, target=target, show_report_context=request.user.has_perm("labs.view_labreport"),
            ),
        },
    )

@never_cache
@login_required
@permission_required(PATIENT_READ, raise_exception=True)
def patient_list(request):
    query = search_query(request)
    patients = Patient.objects.all().order_by('full_name', 'pk')
    if query:
        filters = Q(full_name__icontains=query)
        if query.isascii() and query.isdecimal() and len(query) < 19:
            filters |= Q(pk=int(query))
        patients = patients.filter(filters)
    page = Paginator(patients, 20).get_page(request.GET.get('page'))

    return render(
        request,
        "patients/patient_list.html",
        {"patients": page, "page_obj": page, "query": query},
    )

@never_cache
@login_required
@permission_required(CREATE['patients.patient'], raise_exception=True)
def patient_create(request):
    if request.method == "POST":
        form = PatientForm(request.POST)

        if form.is_valid():
            create_record(form.save(commit=False), request.user)
            return redirect("patients:list")
    else:
        form = PatientForm()

    return render(
        request,
        "patients/patient_form.html",
        {"form": form},
    )

@never_cache
@login_required
@permission_required(PATIENT_READ, raise_exception=True)
def patient_detail(request, pk):
    patient = get_object_or_404(Patient, pk=pk)

    can_view_lab_results = request.user.has_perm("labs.view_labresult")
    lab_results = None
    page = None
    query = search_query(request)

    if can_view_lab_results:
        lab_results = (
            patient.lab_results.active()
            .select_related("lab_test")
            .order_by("-test_date", "-created_at", "-pk")
        )
        if query:
            lab_results = lab_results.filter(
                Q(lab_test__name__icontains=query) | Q(lab_test__code__icontains=query))
        page = Paginator(lab_results, 20).get_page(request.GET.get('page'))
        lab_results = page

    return render(
        request,
        "patients/patient_detail.html",
        {
            "patient": patient,
            "has_voided": can_view_lab_results and patient.lab_results.voided().exists(),
            "can_view_lab_results": can_view_lab_results,
            "lab_results": lab_results,
            "page_obj": page,
            "query": query,
        },
    )
