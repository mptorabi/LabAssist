"""Read-only grouping and plotting for History and Comparison."""
import re
from collections import defaultdict
from decimal import Decimal, InvalidOperation, localcontext
from typing import NamedTuple

from django.core.exceptions import ValidationError

from .structured_schema_v1 import FIELDS
from .structured_storage import validate_structure

NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)\Z")


def numeric_value(text):
    text = text.strip()
    if not NUMBER.fullmatch(text):
        return None
    try:
        value = Decimal(text)
    except InvalidOperation:
        return None
    # copy_abs does not round long input to the active Decimal precision.
    magnitude = value.copy_abs()
    if not value.is_finite() or magnitude > Decimal('1e12'):
        return None
    if value and magnitude < Decimal('1e-12'):
        return None
    return value


class _GroupKey(NamedTuple):
    test_id: int
    unit: str
    reference_range: str
    result_kind: str
    specimen: str
    laboratory: str
    isolated_row: int | None


def _group_key(result, position):
    report = result.report
    specimen = laboratory = ''
    if report is not None and report.patient_id == result.patient_id:
        specimen = report.specimen
        laboratory = report.laboratory_name
    # Strip only to detect absence. Never normalize a label for matching.
    complete = result.unit.strip() and specimen.strip() and laboratory.strip()
    return _GroupKey(result.lab_test_id, result.unit, result.reference_range,
                     result.result_kind, specimen, laboratory, None if complete else position)


FORMAT_LABELS = {
    'exact': 'Exact number', 'bound': 'Threshold', 'range': 'Interval',
    'qualitative': 'Qualitative category', 'ordinal': 'Ordinal category',
    'unavailable': 'Unavailable result', 'text': 'Free text',
    'ambiguous': 'Ambiguous format', 'unsupported': 'Unsupported format',
    'conflict': 'Classification or rule conflict',
}


def _stored_format(result, value):
    """Return a public label and a veto flag without rerunning the parser."""
    missing = object()
    fields = [getattr(result, name, missing) for name in FIELDS]
    if all(item is missing for item in fields) or all(item is None for item in fields):
        return 'No stored structure', False
    invalid = ('Inconsistent structure', True)
    if any(item is missing for item in fields):
        return invalid
    try:
        validate_structure(result)
        kind = result.structured_kind or result.parse_status
        if kind == 'exact' and value is not None and Decimal(result.number_text) != value:
            return invalid
        return FORMAT_LABELS[kind], kind != 'exact'
    except (InvalidOperation, KeyError, TypeError, ValidationError):
        return invalid


def _plot_value(result, key, value, veto):
    """Return an eligible decimal or one deterministic exclusion reason."""
    if result.report is not None and result.report.patient_id != result.patient_id:
        return None, 'Not plotted: inconsistent report link.'
    if not key.result_kind:
        return None, 'Not plotted: result not classified.'
    if key.result_kind in ('qualitative', 'text'):
        return None, f'Not plotted: result classified as {key.result_kind}.'
    if key.result_kind != 'numeric':
        return None, 'Not plotted: unsupported classification.'
    if not key.unit.strip():
        return None, 'Not plotted: unit not recorded.'
    if value is None:
        return None, 'Not plotted: not a supported plain decimal (or outside plotting bounds).'
    if key.isolated_row is not None:
        return None, 'Not plotted: specimen or laboratory not recorded.'
    if veto:
        return None, 'Not plotted: no matching exact structured value.'
    return value, ''


def _chart(unit, observations):
    observations.sort(key=lambda pair: (pair[0].test_date, pair[0].pk))
    start = observations[0][0].test_date
    end = observations[-1][0].test_date
    low = min(v for _, v in observations)
    high = max(v for _, v in observations)
    points = []
    with localcontext() as context:
        # Allow a 255-character result plus integer digits and scaling headroom.
        context.prec = 280
        tick_values = [low] if low == high else [low, (low + high) / 2, high]
        ticks = []
        for value in tick_values:
            y = Decimal(140) if high == low else 220 - 160 * (value-low)/(high-low)
            label = format(value, '.6g')
            if Decimal(label) != value:
                label = '~' + label
            ticks.append({'y': format(y, '.2f'), 'label': label})
        for result, value in observations:
            x = 360 if start == end else 140 + 440 * (result.test_date-start).days / (end-start).days
            y = Decimal(140) if high == low else 220 - 160 * (value-low)/(high-low)
            points.append({'x': format(x, '.2f'), 'y': format(y, '.2f'), 'result': result})
    return {'unit': unit, 'points': points, 'count': len(observations),
            'start': start, 'end': end, 'low': str(low), 'high': str(high),
            'ticks': ticks, 'same_day': start == end}


def grouped_history(results, *, show_report_context=False):
    """Return input-order rows and first-seen groups for one patient.

    Apply scope and date filters before calling. Both views join reports up front.
    Hidden report labels must still separate groups, never change eligibility.
    """
    rows = []
    groups = defaultdict(list)
    for position, result in enumerate(results):
        if getattr(result, 'voided_at', None) is not None:
            continue
        if rows and result.patient_id != rows[0]['result'].patient_id:
            raise ValueError('Comparison must contain one patient.')
        key = _group_key(result, position)
        raw = numeric_value(result.value) if key.result_kind == 'numeric' else None
        label, veto = _stored_format(result, raw)
        value, reason = _plot_value(result, key, raw, veto)
        row = {'result': result, 'reason': reason, 'stored_format': label}
        rows.append(row)
        groups[key].append((row, value))

    sections = []
    chart_number = 0
    for key, members in groups.items():
        labels = {}
        if show_report_context and (key.specimen or key.laboratory):
            labels = {'specimen': key.specimen, 'laboratory': key.laboratory}
        observations = [(row['result'], value) for row, value in members if value is not None]
        charts = []
        if len(observations) >= 2:
            chart_number += 1
            charts.append({**_chart(key.unit, observations), 'number': chart_number,
                           'reference_range': key.reference_range, **labels})
        for row, value in members:
            if value is not None:
                if charts:
                    row['chart_number'] = chart_number
                else:
                    row['reason'] = 'Not plotted: need at least two eligible observations in this group.'
            if row['reason']:
                row.update(labels)
        sections.append({
            **labels, 'reference_range': key.reference_range, 'result_kind': key.result_kind,
            'history_rows': [row for row, _ in members], 'history_charts': charts,
        })
    return rows, sections


def build_history(results, *, show_report_context=False):
    results = list(results)
    if len({(r.patient_id, r.lab_test_id) for r in results}) > 1:
        raise ValueError('History must contain one patient and one catalog test.')
    rows, sections = grouped_history(results, show_report_context=show_report_context)
    return {'history_rows': rows,
            'history_charts': [chart for section in sections for chart in section['history_charts']]}
