"""Display only: never pass preview data to a writer or review proof."""
from .models import LabResult
from .reference_evaluation import evaluate
from .reference_ranges import parse_reference
from .unit_review import review_unit
from .structured_parser import derive


_SYMBOLS = {'lt': '<', 'le': '≤', 'gt': '>', 'ge': '≥'}
_WARNINGS = {
    'ambiguous': 'Ambiguous: more context is needed.',
    'unsupported': 'Unsupported format.',
    'conflict': 'Conflict: check the reported value and selected classification.',
}


def entry_preview(row, patient, report=None):
    value = derive(row['value'], row['result_kind'], row['lab_test'].pk)
    draft = LabResult(patient=patient, **row, **value.storage_fields())
    draft.unit_review = review_unit(draft.lab_test, draft.unit)
    draft.reference_review = parse_reference(draft.reference_range)
    return dict(_value_preview(value), unit_review=draft.unit_review,
                reference_review=draft.reference_review,
                position=evaluate(draft, report_access=True, draft=report))


def _value_preview(result):
    if result.parse_status in _WARNINGS:
        return {'warning': _WARNINGS[result.parse_status]}
    if result.structured_kind == 'exact':
        return {'label': 'Exact number', 'display': result.number_text}
    if result.structured_kind == 'bound':
        operator = _SYMBOLS[result.comparison_operator]
        return {'label': 'Bound, not an exact number', 'display': f'{operator} {result.number_text}'}
    if result.structured_kind == 'text':
        return {'label': 'Text as reported'}
    return {'warning': 'No preview available.'}
