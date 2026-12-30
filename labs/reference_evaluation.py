"""Read-only positions relative to reported limits, never clinical interpretations."""
from dataclasses import dataclass
from decimal import Decimal

from django.core.exceptions import ValidationError

from core.temporal import is_day, validate_day
from .reference_ranges import matches_reference
from .structured_parser import verify_structure
from .structured_schema_v1 import FIELDS
from .structured_storage import validate_structure
from .unit_conversion import conversion_preview
from .unit_review import review_unit


@dataclass(frozen=True)
class Position:
    status: str
    reason: str
    selected: int | None = None
    selection: str = ''


def _context(row, report):
    facts = {}
    patient = row.patient
    birth, day = patient.date_of_birth, row.test_date
    issue = report.report_date if report else None
    if (is_day(day) and is_day(birth) and not validate_day(day, 'Test', birth, issue)
            and not validate_day(issue, 'Report', birth)):
        facts['age'] = day.year - birth.year - ((day.month, day.day) < (birth.month, birth.day))
    sex = patient.sex_assigned_at_birth
    if sex in ('male', 'female', 'intersex'):
        facts['sex'] = sex
    if report:
        for key, value in [('lab', report.laboratory_name), ('specimen', report.specimen)]:
            if value.strip():
                facts[key] = value.strip().casefold()
    return facts


def _match(conditions, facts):
    unknown = False
    for key, expected in conditions.items():
        if key not in facts:
            unknown = True
        elif key == 'age':
            if not expected[0] <= facts[key] <= expected[1]:
                return False
        elif expected != facts[key]:
            return False
    return None if unknown else True


def _compare(row, part, selected):
    def outcome(status, reason):
        selection = ('Unique match: ' + ', '.join(part['conditions']) if part['conditions']
                     else 'Single unconditional range')
        return Position(status, reason, selected, selection)

    if part['kind'] == 'qualitative':
        return outcome('Not evaluable', 'No approved qualitative matching rule.')
    try:
        validate_structure(row)
        verify_structure(row.value, row.result_kind, row.lab_test_id,
                         {k: getattr(row, k) for k in FIELDS})
    except (ValueError, ValidationError):
        return outcome('Not evaluable', 'Missing or inconsistent measurement structure.')
    if (row.result_kind != 'numeric' or row.parse_status != 'parsed'
            or row.structured_kind != 'exact' or row.rule_set_key != 'base:1'):
        return outcome('Not evaluable', 'An exact numeric measurement is required.')
    source = row.reviewed_unit
    if not source or source != review_unit(row.lab_test, row.unit):
        return outcome('Incompatible unit', 'Missing or inconsistent unit review.')
    number = Decimal(row.number_text)
    reason = 'Exact value in the reported result unit.'
    if source['fit'] == 'not_applicable' and not part['unit']:
        reason = 'Exact value; explicitly unitless test.'
    elif source['fit'] != 'listed':
        return outcome('Incompatible unit', 'Result unit missing or not approved for this test.')
    elif part['unit']:
        target = review_unit(row.lab_test, part['unit'])
        if target['fit'] != 'listed':
            return outcome('Incompatible unit', 'Reference unit not approved for this test.')
        if source['key'] != target['key']:
            converted = conversion_preview(row, [target['key']])
            if not converted or converted.calculated is None:
                return outcome('Incompatible unit', 'No approved direct conversion.')
            number = converted.calculated
            reason = f'Exact conversion: {converted.exact_text} {target["symbol"]} ({converted.rule.identifier}).'
    for edge, status in [('lower', 'Below reported range'), ('upper', 'Above reported range')]:
        if part[edge] is None:
            continue
        bound = Decimal(part[edge])
        outside = number < bound if edge == 'lower' else number > bound
        if outside or (number == bound and not part[edge + '_closed']):
            return outcome(status, reason + f' Outside the {edge} limit.')
    return outcome('Within reported range', reason + ' All limits satisfied.')


def evaluate(row, *, report_access=False, draft=None):
    report = row.report if row.report_id else draft
    if row.voided_at or (report and (report.patient_id != row.patient_id or report.replaced_by_id
                                    or report.has_foreign_replacement)):
        return Position('Not evaluable', 'Inactive or inconsistent record.')
    data = row.reference_review
    if data is None:
        return Position('Not evaluable', 'No stored reference review.')
    if not matches_reference(row.reference_range, data):
        return Position('Not evaluable', 'Inconsistent reference structure.')
    if data['status'] != 'parsed':
        status = 'Ambiguous reference' if data['status'] == 'ambiguous' else 'Not evaluable'
        return Position(status, 'Reported reference: ' + data['status'] + '.')
    # Integrity checks above apply to all rows; never use hidden report facts
    # to select a range. Without issue-date access, don't certify linked ages.
    facts = _context(row, report if report_access else None)
    if row.report_id and not report_access:
        facts.pop('age', None)
    matches = [_match(part['conditions'], facts) for part in data['ranges']]
    if matches.count(True) > 1:
        return Position('Ambiguous reference', 'Multiple reported ranges apply.')
    if None in matches:
        return Position('Insufficient context', 'Required facts unavailable; cannot establish a unique match.')
    if True not in matches:
        return Position('No applicable reference', 'No reported conditions match.')
    index = matches.index(True)
    return _compare(row, data['ranges'][index], index + 1)
