"""Explicit transactional writes for the supported web workflows."""
import json
from django.core.serializers.json import DjangoJSONEncoder
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import F
from django.utils import timezone
from labs.structured_parser import derive, verify_structure
from labs.reference_ranges import parse_reference
from labs.unit_review import review_unit
from labs.structured_schema_v1 import FIELDS
from labs.structured_storage import require_unprocessed, unprocessed
from .access import CREATE, READ
from .models import RecordAudit

EDITABLE = {
    'patients.patient': ('full_name', 'date_of_birth', 'sex_assigned_at_birth',
                         'height_cm', 'height_measured_on', 'weight_kg', 'weight_measured_on',
                         'medications', 'medications_as_of', 'underlying_conditions', 'conditions_as_of'),
    'labs.labreport': ('laboratory_name', 'report_number', 'report_date', 'notes',
                       'specimen', 'collection_time_text', 'received_time_text'),
    'labs.labresult': ('test_date', 'value', 'unit', 'reference_range', 'laboratory_flag', 'notes', 'result_kind'),
}


class StaleRecord(Exception):
    pass


def snapshot(record):
    data = {f.attname: getattr(record, f.attname) for f in record._meta.concrete_fields
            if f.name not in ('created_at', 'updated_at', 'revision', 'created_by')}
    if record._meta.label_lower == 'labs.labresult' and unprocessed(record):
        for name in FIELDS:
            data.pop(name, None)
    if record._meta.label_lower == 'labs.labresult' and record.unit_review is None:
        data.pop('unit_review', None)
    if record._meta.label_lower == 'labs.labresult' and record.reference_review is None:
        data.pop('reference_review', None)
        if not record.laboratory_flag:
            data.pop('laboratory_flag', None)
    return json.loads(json.dumps(data, cls=DjangoJSONEncoder))


def log(record, actor, action, reason, before):
    RecordAudit.objects.create(
        record_type=record._meta.label_lower, record_id=record.pk,
        actor=actor, actor_name=actor.get_username(), action=action,
        reason=reason, before=before, after=snapshot(record), revision=record.revision,
    )


def _derive_result(record):
    source = record.value, record.result_kind, record.lab_test_id
    try:
        fields = derive(*source).storage_fields()
        verify_structure(*source, fields)
    except ValueError as exc:
        raise ValidationError('Invalid result source or derived structure.') from exc
    # Assign every column, including NULLs that retire a previous payload.
    for name in FIELDS:
        setattr(record, name, fields[name])


@transaction.atomic
def create_record(record, actor):
    if record.pk or not actor.is_authenticated:
        raise ValueError('A new record and authenticated actor are required.')
    if not actor.has_perms(CREATE[record._meta.label_lower]):
        raise PermissionDenied
    if record._meta.label_lower == 'labs.labresult':
        require_unprocessed(record)
        if record.reference_review is not None:
            raise ValidationError('Reference review must be generated on the server.')
        record.reference_review = parse_reference(record.reference_range)
        if record.unit_review is not None:
            raise ValidationError('Unit review must be generated on the server.')
        _derive_result(record)
        record.unit_review = review_unit(record.lab_test, record.unit)
    record.created_by = actor
    record.full_clean()
    record.save()
    log(record, actor, 'create', '', {})
    return record


@transaction.atomic
def correct_record(model, pk, revision, values, reason, actor):
    reason = reason.strip()
    if not actor.is_authenticated or not reason or len(reason) > 1000:
        raise ValidationError('A correction reason and authenticated actor are required.')
    change = f'{model._meta.app_label}.change_{model._meta.model_name}'
    if not actor.has_perms((*READ[model._meta.label_lower], change)):
        raise PermissionDenied
    allowed = EDITABLE[model._meta.label_lower]
    if set(values) - set(allowed):
        raise ValidationError('Record identities and ownership cannot be changed.')
    # Conditional UPDATE is the first database operation: unlike select_for_update,
    # this also prevents lost updates on SQLite. Audit failure rolls back this write.
    target = model.objects.filter(pk=pk, revision=revision)
    if model._meta.label_lower == 'labs.labresult':
        target = target.active()
    elif model._meta.label_lower == 'labs.labreport':
        target = target.filter(replaced_by__isnull=True)
    if target.update(revision=F('revision') + 1) != 1:
        raise StaleRecord('This record changed. Reload and compare before correcting it.')
    record = model.objects.get(pk=pk)
    before = snapshot(record)
    rederive = model._meta.label_lower == 'labs.labresult' and any(
        name in values and values[name] != getattr(record, name) for name in ('value', 'result_kind')
    )
    for name, value in values.items():
        setattr(record, name, value)
    updates = [*values, 'updated_at']
    if model._meta.label_lower == 'labs.labresult' and record.unit != before['unit']:
        record.unit_review = review_unit(record.lab_test, record.unit)
        updates.append('unit_review')
    if model._meta.label_lower == 'labs.labresult' and record.reference_range != before['reference_range']:
        record.reference_review = parse_reference(record.reference_range)
        updates.append('reference_review')
    if rederive:
        _derive_result(record)
        updates.extend(FIELDS)
    record.full_clean()
    if snapshot(record) == before:
        raise ValidationError('No changes were supplied. Nothing was saved.')
    record.updated_at = timezone.now()
    record.save(update_fields=updates)
    log(record, actor, 'correct', reason, before)
    return record
