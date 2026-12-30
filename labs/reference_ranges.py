"""Reported ranges only. No defaults from population or catalogue data."""
import json
import re
from decimal import Decimal

VERSION = 'reference:1'
WORDS = {'negative', 'non-reactive', 'not detected', 'positive', 'reactive', 'detected'}
NUM = r'[+-]?(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)'
PAIR = re.compile(rf'({NUM})\s*[-–—]\s*({NUM})')
INTERVAL = re.compile(rf'(\[|\()\s*({NUM})\s*,\s*({NUM})\s*(\]|\))')
LIMIT = re.compile(rf'(<=|>=|≤|≥|<|>)\s*({NUM})')
AGE = re.compile(r'(?:age\s*=\s*)?([0-9]{1,3})\s*[-–]\s*([0-9]{1,3})\s*years?')
DIGITS = str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩٫−', '01234567890123456789.-')


def _conditions(prefix):
    values = {}
    for term in prefix.split('&'):
        term = term.strip().casefold()
        age = AGE.fullmatch(term.translate(DIGITS))
        if age:
            key, value = 'age', list(map(int, age.groups()))
            if value[0] > value[1]:
                return None
        elif term in ('male', 'female', 'intersex'):
            key, value = 'sex', term
        elif term in ('fasting', 'non-fasting'):
            key, value = 'fasting', term
        elif term == 'adult':
            key, value = 'population', term  # No invented adult cutoff.
        else:
            key, _, value = (s.strip() for s in term.partition('='))
            if key not in ('specimen', 'lab', 'method', 'fasting', 'condition', 'sex', 'birth sex'):
                return None
            if key == 'sex' and value not in ('male', 'female', 'intersex'):
                return None
            if key == 'birth sex':
                if value not in ('male', 'female', 'intersex'):
                    return None
                key = 'sex'
            if not value or '=' in value:
                return None
        if key in values:
            return None
        values[key] = value
    return values


def _bounds(text):
    if text.casefold() in WORDS:
        return dict(kind='qualitative', expected=text.casefold())
    interval = INTERVAL.fullmatch(text)
    pair = PAIR.fullmatch(text)
    limit = LIMIT.fullmatch(text)
    if interval:
        left, low, high, right = interval.groups()
        lower_closed, upper_closed = left == '[', right == ']'
    elif pair:
        low, high = pair.groups()
        lower_closed = upper_closed = True
    elif limit:
        op, value = limit.groups()
        lower = op[0] in '>≥'
        closed = op in ('>=', '<=', '≥', '≤')
        low, high = (value, None) if lower else (None, value)
        lower_closed, upper_closed = (closed, None) if lower else (None, closed)
    else:
        return None
    if low is not None and high is not None:
        if Decimal(low) > Decimal(high) or (Decimal(low) == Decimal(high) and not (lower_closed and upper_closed)):
            return dict(kind='invalid')
    return dict(kind='numeric', lower=low, upper=high, lower_closed=lower_closed, upper_closed=upper_closed)


def _part(raw):
    prefix, sep, body = raw.partition(':')
    conditions = _conditions(prefix) if sep else {}
    text = (body if sep else raw).strip().translate(DIGITS)
    if conditions is None or not text:
        return dict(raw=raw, kind='invalid')
    bounds = _bounds(text)
    unit = ''
    if bounds is None:
        # Accept a single, case-sensitive unit token after whitespace. Do not
        # discard trailing prose or reinterpret an incomplete expression.
        pieces = text.rsplit(None, 1)
        if len(pieces) == 2 and re.fullmatch(r'[A-Za-zµμ%°0-9/^.*]+', pieces[1]):
            bounds = _bounds(pieces[0])
            unit = pieces[1]
    if not bounds:
        bounds = dict(kind='unsupported')
    return dict(raw=raw, conditions=conditions, unit=unit, **bounds)


def parse_reference(raw):
    parts = [_part(s) for s in re.split(r';|\r\n?|\n', raw)] if raw.strip() else []
    kinds = {p['kind'] for p in parts}
    if not parts:
        status = 'missing'
    elif 'invalid' in kinds:
        status = 'invalid'
    elif 'unsupported' in kinds:
        status = 'unsupported'
    elif len(kinds) != 1 or (len(parts) > 1 and any(not p['conditions'] for p in parts)):
        status = 'ambiguous'
    else:
        status = 'parsed'
    return dict(schema=1, parser=VERSION, source='reported', original=raw, status=status, ranges=parts)


def matches_reference(raw, data):
    if data is None or not isinstance(raw, str):
        return False
    # JSON comparison distinguishes True from 1 and rejects surplus fields.
    try:
        return json.dumps(data, sort_keys=True, allow_nan=False) == json.dumps(parse_reference(raw), sort_keys=True)
    except (ValueError, TypeError, RecursionError):
        return False
