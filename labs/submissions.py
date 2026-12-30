"""One transaction per form, independent of clinical similarity."""
import json
from contextlib import contextmanager
from itertools import groupby
from uuid import UUID, uuid4

from django.core import signing
from django.core.serializers.json import DjangoJSONEncoder
from django.db import IntegrityError, transaction
from django.utils.crypto import constant_time_compare, salted_hmac

from .reference_ranges import parse_reference
from .unit_review import review_unit
from .structured_parser import derive
from .models import LabReport, LabResult, SubmissionReceipt


class SubmissionConflict(Exception):
    pass


def _signer(user, patient, kind):
    return signing.TimestampSigner(salt=f"labs.entry.v2:{kind}:{user.pk}:{patient.pk}")


def issue_token(user, patient, kind):
    return _signer(user, patient, kind).sign(uuid4().hex)


def form_token(request, patient, kind):
    if request.method == "POST":
        tokens = request.POST.getlist("submission_token")
        return tokens[0] if len(tokens) == 1 else ""
    return issue_token(request.user, patient, kind)


@contextmanager
def submit_once(token, user, patient, kind):
    try:
        nonce = UUID(_signer(user, patient, kind).unsign(token, max_age=86400))
    except (signing.BadSignature, ValueError) as exc:
        raise SubmissionConflict("Invalid or expired form. Nothing was saved.") from exc

    # INSERT first: avoid a read-then-write race and SQLite lock upgrades.
    with transaction.atomic():
        try:
            with transaction.atomic():
                SubmissionReceipt.objects.create(nonce=nonce)
        except IntegrityError:
            if not SubmissionReceipt.objects.filter(pk=nonce).exists():
                raise
            raise SubmissionConflict(
                "This form was already saved. No additional record was created."
            ) from None
        # Bind confirmation to the context visible after claiming the write lock.
        patient.refresh_from_db(fields=['date_of_birth', 'sex_assigned_at_birth'])
        yield  # Any exception rolls back the receipt, clinical records and audit.


def _normalize(text):
    return " ".join(text.split()).casefold()


def _matches(patient, header, rows, exclude_report=None):
    number = _normalize(header["report_number"])
    lab = _normalize(header["laboratory_name"])
    day = header["report_date"]
    reports = LabReport.objects.filter(patient=patient, replaced_by__isnull=True).order_by('pk')
    if exclude_report is not None:
        reports = reports.exclude(pk=exclude_report)
    if number or (lab and day):
        for pk, revision, other_number, other_lab, other_day in reports.values_list(
            "pk", "revision", "report_number", "laboratory_name", "report_date"
        ).iterator():
            if (number and number == _normalize(other_number)) or (
                lab and day and day == other_day and lab == _normalize(other_lab)
            ):
                yield pk, revision
        return

    # Sparse headers: compare complete multisets, not one shared result.
    fields = ("lab_test_id", "test_date", "value", "unit")
    expected = sorted((r["lab_test"].pk, r["test_date"], r["value"], r["unit"]) for r in rows)
    first = expected[0]
    candidates = reports.filter(
        results__voided_at__isnull=True,
        results__lab_test_id=first[0], results__test_date=first[1],
        results__value=first[2], results__unit=first[3],
    )
    grouped = LabResult.objects.active().filter(patient=patient, report__in=candidates).order_by(
        "report_id", "pk"
    ).values_list("report_id", "report__revision", *fields)
    for key, group in groupby(grouped.iterator(), lambda row: row[:2]):
        if sorted(row[2:] for row in group) == expected:
            yield key


def review_challenge(user, patient, token, header, rows, *, replacing=None):
    """Bind confirmation to this form, exact proposed content and match set."""
    if user.has_perm("labs.view_labreport"):
        matches = list(_matches(patient, header, rows, replacing))
        if not matches and replacing is None:
            return '', structure_proof(token, rows, header, matches, patient=patient)
        warning = 'A similar report exists for this patient. Verify the source before saving another report.'
        if replacing is not None:
            warning = ('Another similar report exists. Check that only the selected source should be replaced.'
                       if matches else '')
    else:
        # No existence oracle for someone who can enter but cannot read reports.
        matches = None
        warning = "You cannot view previous reports. Verify this is a separate report with an authorized reviewer."
    return warning, structure_proof(token, rows, header, matches, patient=patient)


def structure_proof(token, rows, header=None, matches=None, *, patient):
    values = []
    for row in rows:
        test_id = row['lab_test'].pk
        fields = derive(row['value'], row.get('result_kind', ''), test_id).storage_fields()
        values.append(dict(row, lab_test=test_id, structure=fields,
                           reference_review=parse_reference(row.get('reference_range', '')),
                           unit_review=review_unit(row['lab_test'], row.get('unit', ''))))
    context = [patient.date_of_birth, patient.sex_assigned_at_birth]
    payload = json.dumps([token, header, values, matches, context], cls=DjangoJSONEncoder, sort_keys=True)
    return salted_hmac('labs.review.v4', payload, algorithm='sha256').hexdigest()


class ReviewRequired(Exception):
    """Abort the transaction without consuming the token."""


def require_confirmation(data, proof, *, replacing=False, warning=False):
    if replacing or warning:
        key = 'confirm_replace' if replacing else 'confirm_similar'
        if data.getlist(key) != ['yes']:
            raise ReviewRequired
    # Only legacy direct submissions without a review or warning may omit proof.
    if (replacing or warning or data.get('action') == 'confirm' or 'review_proof' in data
            or 'confirm_similar' in data):
        proofs = data.getlist('review_proof')
        if len(proofs) != 1 or not constant_time_compare(proofs[0], proof):
            raise ReviewRequired
