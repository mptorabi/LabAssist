from django.db.models import Q
from core.search import search_query
from core.access import CREATE, REPORT_READ
from core.audit import create_record
from core.temporal import order_error
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import OperationalError
from django.http import HttpResponse
from django.views.decorators.cache import never_cache
from .replacement import PERMISSIONS, ReplacementForm, retire_source, source_state
from django.contrib.auth.decorators import login_required, permission_required
from django.core.paginator import Paginator
from .submissions import (
    ReviewRequired, SubmissionConflict, form_token, require_confirmation,
    review_challenge, submit_once,
)
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_GET

from patients.models import Patient

from .entry_catalog import entry_catalog
from .entry_preview import entry_preview
from .reference_evaluation import evaluate
from .trends import TARGETS
from .models import LabPanel, LabReport, LabResult, LabTest
from .report_forms import LabReportEntryForm, LabReportResultFormSet, LabReportResultRowForm


MAX_ROWS = 100
ROW_FIELDS = tuple(LabReportResultRowForm.base_fields)


def _panel_tests(panels):
    """Stable ordering; overlapping presets never duplicate a row."""
    tests = {}
    for panel in panels:
        for item in panel.items.filter(lab_test__is_active=True).select_related(
            "lab_test"
        ).order_by("position", "pk"):
            tests.setdefault(item.lab_test_id, item.lab_test)
    return list(tests.values())


def _submitted_rows(data, formset):
    """Read raw text only after validating bounded management counts."""
    management = formset.management_form
    if not management.is_valid():
        return None
    total = management.cleaned_data["TOTAL_FORMS"]
    initial = management.cleaned_data["INITIAL_FORMS"]
    if not 0 <= initial <= total <= MAX_ROWS:
        return None
    return [
        {field: data.get(f"results-{i}-{field}", "") for field in ROW_FIELDS}
        for i in range(total)
    ]


@never_cache
@login_required
@permission_required(CREATE['labs.labreport'], raise_exception=True)
@require_http_methods(["GET", "POST"])
def lab_report_create(request, patient_pk, report_pk=None):
    if report_pk is not None and not request.user.has_perms(PERMISSIONS):
        raise PermissionDenied
    patient = get_object_or_404(Patient, pk=patient_pk)
    original, retiring, replacement_form, kind = None, [], None, 'report'
    if report_pk is not None:
        original = get_object_or_404(LabReport, pk=report_pk, patient=patient)
        try:
            kind, retiring = source_state(original, patient)
        except SubmissionConflict as exc:
            return HttpResponse(str(exc), status=409, content_type='text/plain')
        saving = request.method == 'POST' and request.POST.get('action') in ('save', 'confirm')
        replacement_form = ReplacementForm(request.POST if saving else None)
    panels = LabPanel.objects.filter(is_active=True).order_by("name", "code")
    source = request.POST if request.method == "POST" else request.GET
    requested_codes = source.getlist("panels")
    selected_panels = list(panels.filter(code__in=requested_codes))
    selected_codes = [panel.code for panel in selected_panels]
    error = None
    if set(requested_codes) != set(selected_codes):
        error = "One or more selected panels are unavailable."

    # Panels are entry presets, not an authorization boundary. Any active
    # catalog test may be explicitly added; inactive/unknown IDs remain invalid.
    allowed_tests = LabTest.objects.filter(is_active=True)
    bound_data = request.POST if request.method == "POST" else None
    initial_rows = []
    if request.method == "GET" and not error:
        tests = _panel_tests(selected_panels)
        if len(tests) > MAX_ROWS:
            error = "Select fewer panels. A report supports up to 100 rows."
        else:
            initial_rows = [{"lab_test": test.pk} for test in tests]
            if requested_codes and not tests:
                error = "The selected panels contain no active tests."

    header_form = LabReportEntryForm(bound_data, instance=LabReport(patient=patient))
    result_formset = LabReportResultFormSet(
        bound_data, prefix="results", initial=initial_rows,
        form_kwargs={"allowed_tests": allowed_tests},
    )
    review_rows = []
    reviewing = False
    entry_notice = ""
    token = form_token(request, patient, kind)
    warning = proof = conflict_message = ""

    if request.method == "POST":
        actions = request.POST.getlist('action')
        action = actions[0] if len(actions) == 1 else None
        raw_rows = _submitted_rows(request.POST, result_formset)
        if raw_rows is None:
            error = "Invalid or missing row count. A report supports up to 100 rows."
        elif not error and action in ("add_panels", "add_test", "remove_blank"):
            additions = []
            if action == "add_panels":
                codes = request.POST.getlist("add_panels")
                new_panels = list(panels.filter(code__in=codes))
                if not codes or set(codes) != {p.code for p in new_panels}:
                    error = "Choose available panels to add."
                else:
                    additions = _panel_tests(new_panels)
                    if not additions:
                        error = "The selected panels contain no active tests."
            elif action == "add_test":
                test_id = request.POST.get("add_test", "")
                # Avoid passing arbitrarily large or malformed identifiers to SQLite.
                if test_id.isascii() and test_id.isdigit() and len(test_id) <= 18:
                    test = allowed_tests.filter(pk=test_id).first()
                else:
                    test = None
                if test is None:
                    error = "Choose an available test to add."
                else:
                    additions = [test]
            else:
                # Never discard a populated row; clear it explicitly before removal.
                before = len(raw_rows)
                raw_rows = [row for row in raw_rows if any(
                    str(row[field]).strip() for field in ROW_FIELDS if field != "lab_test"
                )]
                entry_notice = f"Removed {before - len(raw_rows)} entirely blank row(s)."

            seen = {str(row["lab_test"]) for row in raw_rows}
            new_rows = [{"lab_test": test.pk} for test in additions if str(test.pk) not in seen]
            if len(raw_rows) + len(new_rows) > MAX_ROWS:
                error = "No rows added. A report supports up to 100 rows."
            elif not error:
                raw_rows.extend(new_rows)
                if action != "remove_blank":
                    entry_notice = f"Added {len(new_rows)} row(s). Existing rows were kept."

            # Adding controls must work with incomplete headers and invalid result
            # text. Re-render the raw fields, not cleaned_data (which can strip text).
            header_form = LabReportEntryForm(
                initial={field: request.POST.get(field, "") for field in header_form.fields},
                instance=LabReport(patient=patient),
            )
            result_formset = LabReportResultFormSet(
                prefix="results", initial=raw_rows,
                form_kwargs={"allowed_tests": allowed_tests},
            )
        elif not error and action in ("review", "save", "confirm", "edit"):
            header_valid = header_form.is_valid()
            rows_valid = result_formset.is_valid()
            if header_valid and rows_valid:
                completed = []
                for row_form in result_formset:
                    data = row_form.cleaned_data
                    if not data.get("value", "").strip():
                        continue
                    day = data.get('test_date') or header_form.cleaned_data['default_test_date']
                    conflict = order_error(day, patient.date_of_birth, header_form.cleaned_data['report_date'])
                    if conflict:
                        row_form.add_error('test_date', conflict)
                        rows_valid = False
                        continue
                    completed.append(row_form)
                    review_rows.append({
                        "lab_test": data["lab_test"],
                        "test_date": day,
                        **{field: data[field] for field in ("value", "unit", "reference_range", "laboratory_flag", "notes", "result_kind")},
                    })
                if not rows_valid:
                    review_rows.clear()
                elif action in ('save', 'confirm'):
                    target, field = header_form, 'report_date'
                    try:
                        with submit_once(token, request.user, patient, kind):
                            warning, proof = review_challenge(
                                request.user, patient, token, header_form.cleaned_data, review_rows,
                                replacing=report_pk,
                            )
                            if original and (not replacement_form.is_valid() or
                                             len(request.POST.getlist('reason')) != 1):
                                raise ReviewRequired
                            require_confirmation(request.POST, proof, replacing=original is not None,
                                                 warning=bool(warning))
                            report = header_form.save(commit=False)
                            create_record(report, request.user)
                            for target, row in zip(completed, review_rows):
                                field = 'test_date'
                                result = LabResult(patient=patient, report=report, **row)
                                create_record(result, request.user)
                            if original:
                                retire_source(source=original, successor=report, patient=patient,
                                              actor=request.user, kind=kind,
                                              reason=replacement_form.cleaned_data['reason'])
                    except ReviewRequired:
                        reviewing = True
                        error = 'Review the current report and confirm again. Nothing was saved.'
                        if original:
                            error = 'Review the proposed replacement, enter one reason and confirm again.'
                    except OperationalError:
                        return HttpResponse('Database unavailable. Check history before retrying.', status=503)
                    except SubmissionConflict as exc:
                        conflict_message = str(exc)
                    except ValidationError as exc:
                        if set(getattr(exc, 'error_dict', {})) != {field}:
                            raise
                        target.add_error(None, exc)
                        review_rows.clear()
                    else:
                        if original:
                            return redirect('labs:report_detail', patient_pk=patient.pk, report_pk=report.pk)
                        return redirect('patients:detail', pk=patient.pk)
                elif action == 'review':
                    reviewing = True
                    warning, proof = review_challenge(
                        request.user, patient, token, header_form.cleaned_data, review_rows,
                        replacing=report_pk,
                    )
        elif not error:
            error = "Choose an available action. Nothing was saved."

    if reviewing:
        # Display copies only, after proof and writer handling.
        review_rows = [dict(row, preview=entry_preview(row, patient, header_form.instance)) for row in review_rows]
    catalog = entry_catalog()
    tests_by_id = {test["id"]: test for test in catalog}
    for row_form in result_formset:
        test = tests_by_id.get(str(row_form["lab_test"].value()))
        label = f'{test["name"]} ({test["code"]})' if test else "Unavailable test"
        row_form.test_label = label
        if test:
            row_form.fields["unit"].widget.attrs["list"] = f'unit-options-{test["id"]}'
        for name in ("value", "unit", "reference_range", "laboratory_flag", "test_date", "notes", "result_kind"):
            row_form.fields[name].widget.attrs.update({
                "aria-label": f"{label}: {row_form.fields[name].label}",
                "autocomplete": "off",
            })

    return render(request, "labs/lab_report_entry.html", {
        "patient": patient, "panels": panels, "selected_codes": selected_codes,
        "header_form": header_form, "result_formset": result_formset,
        'original': original, 'retiring': retiring, 'replacement_form': replacement_form,
        "review_rows": review_rows, "reviewing": reviewing,
        "entry_error": error, "entry_notice": entry_notice,
        "test_search_data": catalog,
        "submission_token": token, "submission_conflict": conflict_message,
        "similar_warning": warning, "review_proof": proof,
    }, status=409 if conflict_message else 200)


@never_cache
@login_required
@permission_required(REPORT_READ, raise_exception=True)
@require_GET
def lab_report_list(request, patient_pk):
    patient = get_object_or_404(Patient, pk=patient_pk)
    reports = patient.lab_reports.select_related('replaces', 'replaced_by').order_by("-created_at", "-pk")
    query = search_query(request)
    if query:
        reports = reports.filter(Q(laboratory_name__icontains=query) | Q(report_number__icontains=query))
    page = Paginator(reports, 20).get_page(request.GET.get("page"))
    return render(request, "labs/lab_report_list.html", {
        "patient": patient,
        "page_obj": page,
        "query": query,
    })


@never_cache
@login_required
@permission_required(REPORT_READ, raise_exception=True)
@require_GET
def lab_report_detail(request, patient_pk, report_pk):
    report = get_object_or_404(
        LabReport.objects.select_related("patient", "replaces", "replaced_by"),
        pk=report_pk,
        patient_id=patient_pk,
    )
    if report.has_foreign_replacement or report.results.exclude(patient_id=patient_pk).exists():
        return HttpResponse('Report unavailable: inconsistent patient links require review.',
                            status=409, content_type='text/plain; charset=utf-8')
    results = (report.results.filter(patient_id=patient_pk).select_related('lab_test', 'patient', 'report__replaces', 'report__replaced_by')
               .order_by('test_date', 'lab_test__name', 'pk'))
    query = search_query(request)
    if query:
        results = results.filter(Q(lab_test__name__icontains=query) | Q(lab_test__code__icontains=query))
    page = Paginator(results, 20).get_page(request.GET.get('page'))
    # Only the REPORT_READ protected detail page may use stored report facts.
    for result in page:
        result.reference_position = evaluate(result, report_access=True)
    return render(request, "labs/lab_report_detail.html", {
        "patient": report.patient,
        "report": report,
        "results": page,
        "display_targets": TARGETS,
        "page_obj": page,
        "query": query,
    })
