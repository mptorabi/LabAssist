"""Display only: never pass preview data to a writer or review proof."""
from .unit_review import review_unit
from .structured_parser import derive


_SYMBOLS = {'lt': '<', 'le': '≤', 'gt': '>', 'ge': '≥'}
_WARNINGS = {
    'ambiguous': 'Ambiguous: more context is needed.',
    'unsupported': 'Unsupported format.',
    'conflict': 'Conflict: check the reported value and selected classification.',
}


def entry_preview(row):
    return dict(_value_preview(row), unit_review=review_unit(row['lab_test'], row['unit']))


def _value_preview(row):
    """Use only validated source fields and the offline base rules."""
    result = derive(row['value'], row['result_kind'], row['lab_test'].pk)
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
