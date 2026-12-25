"""Validate already supplied storage values; never derive anything from raw text."""
import re
from decimal import Decimal

from django.core.exceptions import ValidationError

from .structured_schema_v1 import FIELDS, LENGTHS, OPERATORS, PAYLOAD, REASONS, SHAPES

NUMBER = re.compile(r'-?(?:0|[1-9][0-9]{0,37})(?:\.[0-9]{0,37}[1-9])?')
PROFILE = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]*:[1-9][0-9]*')
CODE = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]*')
ALLOWED = {'numeric': ('exact', 'bound', 'range', 'unavailable'),
           'qualitative': ('qualitative', 'ordinal', 'unavailable'), 'text': ('text',)}


def unprocessed(record):
    return all(getattr(record, name) is None for name in FIELDS)


def require_unprocessed(record):
    if not unprocessed(record):
        raise ValidationError('Structured fields must be derived by the server, not supplied on creation.')


def validate_structure(record):
    if unprocessed(record):
        return
    for name, size in LENGTHS.items():
        value = getattr(record, name)
        if size and value is not None and (not isinstance(value, str) or not 0 < len(value) <= size):
            raise ValidationError('Invalid structured text field.')
    if (type(record.parser_version) is not int or record.parser_version != 1
            or not PROFILE.fullmatch(record.rule_set_key or '')):
        raise ValidationError('Invalid structured result provenance.')
    kind = record.structured_kind
    supplied = {name for name in PAYLOAD if getattr(record, name) is not None}
    if record.parse_status != 'parsed':
        if kind is not None or supplied or record.parse_reason not in REASONS.get(record.parse_status, ()):
            raise ValidationError('Invalid non-success state.')
        return
    if (record.parse_reason is not None or kind not in ALLOWED.get(record.result_kind, ())
            or supplied != set(SHAPES[kind])):
        raise ValidationError('Structured payload does not match its shape or classification.')
    if record.rule_set_key == 'base:1' and kind not in ('exact', 'bound', 'text'):
        raise ValidationError('Shape not supported by the base profile.')
    if kind == 'bound' and record.comparison_operator not in OPERATORS:
        raise ValidationError('Invalid threshold operator.')
    if record.result_code is not None and not CODE.fullmatch(record.result_code):
        raise ValidationError('Invalid category code.')
    for number in (record.number_text, record.lower_text, record.upper_text):
        if number is not None and (not NUMBER.fullmatch(number) or number == '-0'):
            raise ValidationError('Expected canonical V1 decimal text.')
    if kind == 'range' and (Decimal(record.lower_text) < 0 or
                            Decimal(record.lower_text) > Decimal(record.upper_text)):
        raise ValidationError('Expected ordered unsigned V1 endpoints.')
