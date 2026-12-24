"""Frozen schema shared with migration 0014. Add a new module for later revisions."""
from django.db import models
from django.db.models import Q

LENGTHS = {
    'parse_status': 16, 'parser_version': None, 'rule_set_key': 100,
    'parse_reason': 32, 'structured_kind': 16, 'comparison_operator': 2,
    'number_text': 78, 'lower_text': 78, 'upper_text': 78, 'result_code': 64,
}
FIELDS = tuple(LENGTHS)
PAYLOAD = FIELDS[5:]
OPERATORS = ('lt', 'le', 'gt', 'ge')
REASONS = {
    'ambiguous': ('context_required', 'multiple_matches'),
    'unsupported': ('syntax', 'precision_limit', 'reversed_range', 'composite'),
    'conflict': ('classification_mismatch', 'profile_mismatch'),
}
SHAPES = {
    'exact': ('number_text',), 'bound': ('number_text', 'comparison_operator'),
    'range': ('lower_text', 'upper_text'), 'qualitative': ('result_code',),
    'ordinal': ('result_code',), 'unavailable': ('result_code',), 'text': (),
}


def field(name):
    options = dict(null=True, blank=True, editable=False)
    if name == 'parser_version':
        return models.PositiveSmallIntegerField(**options)
    return models.CharField(max_length=LENGTHS[name], **options)


def _null(names):
    return Q(**{name + '__isnull': True for name in names})


def _present(name):
    return Q(**{name + '__isnull': False}) & ~Q(**{name: ''})


def constraint():
    # Make each equality/membership test false, not UNKNOWN, for missing data.
    provenance = (Q(parser_version__isnull=False, parser_version=1, parse_status__isnull=False)
                  & _present('rule_set_key'))
    shapes = Q()
    for kind, required in SHAPES.items():
        branch = Q(structured_kind=kind) & _null(n for n in PAYLOAD if n not in required)
        for name in required:
            branch &= _present(name)
        if kind == 'bound':
            branch &= Q(comparison_operator__in=OPERATORS)
        shapes |= branch
    parsed = Q(parse_status='parsed', parse_reason__isnull=True, structured_kind__isnull=False) & shapes
    failures = Q()
    for status, reasons in REASONS.items():
        failures |= Q(parse_status=status, parse_reason__in=reasons)
    refused = Q(parse_reason__isnull=False, structured_kind__isnull=True) & _null(PAYLOAD) & failures
    return models.CheckConstraint(name='labs_result_structure_v1',
                                  condition=_null(FIELDS) | (provenance & (parsed | refused)))
