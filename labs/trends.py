"""Read-only, patient-scoped display decisions for trends and report exports."""
from dataclasses import dataclass

from django.core.exceptions import ValidationError
from django.db.models import F, Q

from .conversion_rules_v1 import ACTIVE
from .reference_evaluation import Position, evaluate
from .structured_parser import verify_structure
from .structured_schema_v1 import FIELDS
from .structured_storage import validate_structure
from .unit_conversion import conversion_preview
from .unit_review import review_unit

TARGETS = {rule.target: rule.symbol for rule in ACTIVE}
UNIT_OPTIONS = [('', 'As recorded'), *[(key, f'Hemoglobin — {symbol}')
                                      for key, symbol in TARGETS.items()]]


def requested_unit(query):
    values = query.getlist('display_unit')
    if not values or values == ['']:
        return ''
    if len(values) != 1 or values[0] not in TARGETS:
        raise ValueError('Invalid display unit.')
    return values[0]


def trend_source(queryset):
    """Restrict an already authorized queryset before counting, slicing or plotting."""
    # Keep the patient's own mislinked observation for review only. Its foreign
    # report must not supply context, conversions, chart points or PDF history.
    return queryset.active().filter(report__replaced_by__isnull=True).select_related(
        'patient', 'lab_test', 'report__replaces', 'report__replaced_by',
    )


def export_source(queryset, target):
    rows = trend_source(queryset).filter(
        Q(report=None) | Q(report__patient_id=F('patient_id')),
        Q(report__replaces=None) | Q(report__replaces__patient_id=F('patient_id')),
    )
    return rows if target else rows.select_related(None).select_related('lab_test').defer(*FIELDS)


@dataclass(frozen=True)
class Measurement:
    status: str
    reason: str = ''
    standard: str = ''
    axis: str = ''
    exact: str = ''
    rule: str = ''
    blocked: bool = False

    @property
    def display(self):
        return f'{self.exact} {self.axis}' if self.exact else ''


def measurement(row, target=''):
    """Decide the unit path. Group membership additionally requires context equality."""
    if target and target not in TARGETS:
        raise ValueError('Invalid display unit.')
    report = row.report
    if getattr(row, 'voided_at', None) or (report and (
            report.patient_id != row.patient_id or getattr(report, 'replaced_by_id', None)
            or getattr(report, 'has_foreign_replacement', False))):
        return Measurement('Unavailable', 'Inactive or inconsistent record.', blocked=True)
    if not hasattr(row, 'unit_review'):  # original recorded-only projections
        return Measurement('Recorded only', blocked=bool(target))
    unit = row.reviewed_unit
    requested = bool(target and any(rule.code == row.lab_test.code and rule.target == target
                                    for rule in ACTIVE))

    def refused(reason, *, unsafe=False):
        return Measurement('Requires review' if unsafe else 'Recorded only', reason,
                           blocked=unsafe or requested)

    if unit is None:
        return refused('No stored unit review.')
    if unit.get('invalid') or unit != review_unit(row.lab_test, row.unit):
        return refused('Inconsistent unit review.', unsafe=True)
    if unit['fit'] == 'custom' and not requested:
        return Measurement('Recorded only', 'Custom test: exact recorded labels only; no unit equivalence inferred.')
    if unit['fit'] != 'listed':
        return refused('No approved unit match for this test.', unsafe=True)
    if row.result_kind != 'numeric' or row.structured_kind != 'exact' or row.rule_set_key != 'base:1':
        return Measurement('Recorded only', 'Requires a reviewed exact numeric value.',
                           standard=unit['symbol'], blocked=True)
    try:
        validate_structure(row)
        verify_structure(row.value, row.result_kind, row.lab_test_id,
                         {name: getattr(row, name) for name in FIELDS})
    except (ValueError, ValidationError):
        return refused('Inconsistent measurement.', unsafe=True)
    if not requested or unit['key'] == target:
        return Measurement('Direct', standard=unit['symbol'],
                           axis=unit['symbol'] if requested else row.unit, exact=row.number_text)
    preview = conversion_preview(row, [target])
    if not preview or preview.calculated is None:
        return Measurement('Conversion unavailable', preview.reason if preview else 'Inactive record.',
                           standard=unit['symbol'], blocked=True)
    return Measurement('Converted', standard=unit['symbol'], axis=preview.rule.symbol,
                       exact=preview.exact_text, rule=preview.rule.identifier)


def position(row, report_access):
    if not hasattr(row, 'reference_review'):
        return Position('Not evaluable', 'No stored reference review.')
    return evaluate(row, report_access=report_access)
