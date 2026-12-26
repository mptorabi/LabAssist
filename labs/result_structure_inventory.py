"""Read-only inventory of persisted V1 states. Never derive from source values."""
from django.core.exceptions import ValidationError

from .models import LabResult
from .structured_schema_v1 import FIELDS, REASONS
from .structured_storage import unprocessed, validate_structure


def storage_state(row):
    if unprocessed(row):
        return 'unprocessed'
    try:
        validate_structure(row)
    except ValidationError:
        return 'invalid'
    return row.parse_status


def _empty_group(by_reason):
    group = dict(total=0, unprocessed=0, parsed=0, **dict.fromkeys(REASONS, 0),
                 invalid=0, unclassified=0, declared_composite=0)
    if by_reason:
        group['reasons'] = {status: dict.fromkeys(keys, 0) for status, keys in REASONS.items()}
    return group


def summarize_result_structure(*, by_reason=False):
    """Return only aggregate counts. A read failure must abort the whole report."""
    groups = {name: _empty_group(by_reason) for name in ('active', 'voided')}
    rows = LabResult.objects.order_by().values_list('voided_at', 'result_kind', *FIELDS, named=True)
    for row in rows.iterator(chunk_size=1000):
        group = groups['active' if row.voided_at is None else 'voided']
        state = storage_state(row)
        group['total'] += 1
        group[state] += 1
        # Only validated V1 reason keys can appear in the breakdown.
        if by_reason and state in REASONS:
            group['reasons'][state][row.parse_reason] += 1
        # Overlapping dimensions, never additional observations.
        if row.result_kind == '':
            group['unclassified'] += 1
        if state == 'unsupported' and row.parse_reason == 'composite':
            group['declared_composite'] += 1
    return groups
