"""Read-only conversion of one authorized result, never of a previous preview."""
from dataclasses import dataclass
from decimal import Context, Decimal, ROUND_HALF_EVEN, localcontext

from django.core.exceptions import ValidationError

from .conversion_rules_v1 import RULES, VERSION, Rule
from .structured_parser import verify_structure
from .structured_schema_v1 import FIELDS
from .structured_storage import unprocessed, validate_structure
from .unit_review import review_unit


@dataclass(frozen=True)
class Preview:
    reason: str = ''
    choices: tuple[Rule, ...] = ()
    rule: Rule | None = None
    calculated: Decimal | None = None
    display: str = ''
    rounded: bool = False
    version: str = VERSION

    @property
    def exact_text(self):
        return format(self.calculated, 'f') if self.calculated is not None else ''


def _calculate(number, choices, rule):
    # V1 input: <=76 digits. Factor: <=20. Avoid ambient precision/rounding.
    with localcontext(Context(prec=100, rounding=ROUND_HALF_EVEN)):
        exact = Decimal(number) * rule.factor
        shown = exact.quantize(Decimal('0.001'))
        if not shown and exact:
            shown = exact  # A nonzero measurement must never display as zero.
        display = format(shown, 'f').rstrip('0').rstrip('.')
        return Preview(choices=choices, rule=rule, calculated=exact,
                       display=display, rounded=shown != exact)


def conversion_preview(result, targets=()):
    if result.voided_at is not None:
        return None
    if result.report_id:
        report = result.report
        if (report.replaced_by_id or report.patient_id != result.patient_id
                or report.has_foreign_replacement):
            return None
    if unprocessed(result):
        return Preview('No stored value structure. Historical results are not converted.')
    try:
        validate_structure(result)
    except ValidationError:
        return Preview('Invalid stored value structure.')
    if result.structured_kind == 'bound':
        return Preview('A threshold is not an exact measurement.')
    if result.result_kind != 'numeric':
        return Preview('A numeric classification is required.')
    if result.structured_kind != 'exact' or result.parse_status != 'parsed':
        return Preview('Only exact numbers are supported, not intervals or unresolved values.')
    if result.rule_set_key != 'base:1':
        return Preview('Unsupported value profile.')
    unit = result.reviewed_unit
    if unit is None:
        return Preview('No stored unit review. Historical units are not inferred.')
    if unit.get('invalid'):
        return Preview('Invalid stored unit review.')
    if unit['status'] != 'known':
        return Preview(f"Reported unit is {unit['status']}.")
    if unit['fit'] != 'listed' or unit['code'] != result.lab_test.code:
        return Preview('Unit or test identity is not eligible for conversion.')
    choices = tuple(rule for rule in RULES.values()
                    if rule.code == unit['code'] and rule.source == unit['key'])
    if not choices:
        return Preview('No approved direct conversion for this test and unit.')
    if not targets:
        return Preview(choices=choices)
    if len(targets) != 1 or targets[0] not in {rule.target for rule in choices}:
        return Preview('Destination not permitted.', choices)

    # Only on explicit request: check for drift, never repair or persist a snapshot.
    try:
        verify_structure(result.value, result.result_kind, result.lab_test_id,
                         {key: getattr(result, key) for key in FIELDS})
        if unit != review_unit(result.lab_test, result.unit):
            return Preview('Unit review no longer matches this test and source.')
    except ValueError:
        return Preview('Stored measurement does not match the source.')
    rule = RULES[unit['code'], unit['key'], targets[0]]
    return _calculate(result.number_text, choices, rule)
