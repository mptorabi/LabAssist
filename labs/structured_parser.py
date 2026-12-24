"""Offline V1 derivation. No profile lookup, model writes or entry integration."""
import re
from dataclasses import dataclass
from decimal import Decimal

from .structured_schema_v1 import FIELDS, LENGTHS
from .structured_storage import ALLOWED, CODE, PROFILE, validate_structure

_DIGITS = str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩', '01234567890123456789')
_UNSIGNED = r'[0-9]+(?:\.[0-9]+)?'
_SIGNED = rf'[+-]?{_UNSIGNED}'
_BOUND = re.compile(rf'(<=|>=|<|>) *({_SIGNED})')
_RANGE = re.compile(rf'({_UNSIGNED}) *- *({_UNSIGNED})')
_OPERATORS = {'<': 'lt', '<=': 'le', '>': 'gt', '>=': 'ge'}
_CODED = frozenset(('qualitative', 'ordinal', 'unavailable'))
_SHAPES = _CODED | {'exact', 'bound', 'range'}


def _normalize(value):
    return value.strip().translate(_DIGITS).replace('≤', '<=').replace('≥', '>=')


def _valid_token(token):
    return (type(token) is str and 0 < len(token) <= 255 and '\x00' not in token
            and token == _normalize(token))


def _valid_id(value):
    return type(value) is int and value > 0


@dataclass(frozen=True, slots=True)
class RuleSet:
    """Trusted, test-specific rules. Token entries are (normalized spelling, shape, code)."""
    key: str
    lab_test_id: int
    shapes: frozenset[str]
    tokens: tuple[tuple[str, str, str], ...] = ()
    composites: frozenset[str] = frozenset()

    def __post_init__(self):
        if (not _valid_id(self.lab_test_id) or type(self.key) is not str
                or len(self.key) > LENGTHS['rule_set_key'] or not PROFILE.fullmatch(self.key)
                or self.key.startswith('base:')):
            raise ValueError('Invalid or reserved profile identity.')
        if (type(self.shapes) is not frozenset or not self.shapes <= _SHAPES
                or type(self.tokens) is not tuple or type(self.composites) is not frozenset
                or not all(_valid_token(t) for t in self.composites)
                or not (self.shapes or self.composites)):
            raise ValueError('Invalid profile configuration.')
        seen = set()
        for entry in self.tokens:
            if type(entry) is not tuple or len(entry) != 3:
                raise ValueError('Expected a token, shape and code.')
            token, shape, code = entry
            if (not _valid_token(token) or type(shape) is not str or shape not in _CODED
                    or shape not in self.shapes or type(code) is not str
                    or len(code) > LENGTHS['result_code'] or not CODE.fullmatch(code)
                    or entry in seen):
                raise ValueError('Invalid or duplicate profile mapping.')
            seen.add(entry)


@dataclass(frozen=True, slots=True)
class Derivation:
    value: str
    result_kind: str
    lab_test_id: int
    rule_set_key: str
    parse_status: str
    parser_version: int = 1
    parse_reason: str | None = None
    structured_kind: str | None = None
    comparison_operator: str | None = None
    number_text: str | None = None
    lower_text: str | None = None
    upper_text: str | None = None
    result_code: str | None = None

    def __post_init__(self):
        validate_structure(self)

    def storage_fields(self):
        """Detached snapshot, not permission to persist a client-supplied structure."""
        return {name: getattr(self, name) for name in FIELDS}


def _canonical(source):
    number = Decimal(source)
    integer, _, fraction = source.lstrip('+-').partition('.')
    integer = integer.lstrip('0') or '0'
    fraction = fraction.rstrip('0')
    if len(integer) > 38 or len(fraction) > 38:
        return None
    sign = '-' if number < 0 else ''
    return sign + integer + ('.' + fraction if fraction else '')


def _candidates(token, rules, interval):
    if re.fullmatch(_SIGNED, token):
        yield 'exact', {'number_text': token}
    bound = _BOUND.fullmatch(token)
    if bound:
        yield 'bound', {'comparison_operator': _OPERATORS[bound[1]], 'number_text': bound[2]}
    if rules is not None:
        if interval and 'range' in rules.shapes:
            yield 'range', {'lower_text': interval[1], 'upper_text': interval[2]}
        for spelling, shape, code in rules.tokens:
            if token == spelling:
                yield shape, {'result_code': code}


def derive(value, result_kind, lab_test_id, rule_set=None, parser_version=1):
    """Derive from accepted input and trusted rules only. None selects base:1."""
    if type(parser_version) is not int or parser_version != 1:
        raise ValueError('Unknown parser version.')
    if (not _valid_id(lab_test_id) or type(result_kind) is not str
            or result_kind not in ('', 'numeric', 'qualitative', 'text')):
        raise ValueError('Invalid source identity or classification.')
    if type(value) is not str or len(value) > 255 or not value.strip() or '\x00' in value:
        raise ValueError('Expected a nonblank transcription of at most 255 characters.')
    if rule_set is not None and (type(rule_set) is not RuleSet or rule_set.lab_test_id != lab_test_id):
        raise ValueError('Expected a trusted profile for this test.')
    key = rule_set.key if rule_set else 'base:1'
    shapes = rule_set.shapes if rule_set else ('exact', 'bound')

    def outcome(status, reason=None, **payload):
        return Derivation(value, result_kind, lab_test_id, key, status, parse_reason=reason, **payload)

    token = _normalize(value)
    if result_kind == 'text':
        return outcome('parsed', structured_kind='text')
    if not result_kind:
        return outcome('ambiguous', 'context_required')
    if rule_set and token in rule_set.composites:
        return outcome('unsupported', 'composite')

    interval = _RANGE.fullmatch(token)
    candidates = list(_candidates(token, rule_set, interval))
    if not candidates:
        if re.fullmatch(r'[+-]?(?:nan|inf|infinity)', token, re.ASCII | re.IGNORECASE):
            return outcome('unsupported', 'syntax')
        if (interval or re.fullmatch(r'[0-9]+\++', token)
                or all(c.isalpha() or c == ' ' for c in token)):
            return outcome('ambiguous', 'context_required')
        return outcome('unsupported', 'syntax')

    permitted = [(kind, data) for kind, data in candidates if kind in shapes]
    if not permitted:
        return outcome('conflict', 'profile_mismatch')
    matches = [(kind, data) for kind, data in permitted if kind in ALLOWED[result_kind]]
    if not matches:
        return outcome('conflict', 'classification_mismatch')
    if len(matches) > 1:
        return outcome('ambiguous', 'multiple_matches')

    kind, data = matches[0]
    for field in ('number_text', 'lower_text', 'upper_text'):
        if field in data:
            data[field] = _canonical(data[field])
            if data[field] is None:
                return outcome('unsupported', 'precision_limit')
    if kind == 'range' and Decimal(data['lower_text']) > Decimal(data['upper_text']):
        return outcome('unsupported', 'reversed_range')
    return outcome('parsed', structured_kind=kind, **data)


def verify_structure(value, result_kind, lab_test_id, fields, rule_set=None, parser_version=1):
    """Check an entire V1 snapshot against a fresh derivation, never trusting its provenance."""
    expected = derive(value, result_kind, lab_test_id, rule_set, parser_version)
    if (type(fields) is not dict or fields.keys() != set(FIELDS)
            or any(type(fields[k]) is not type(v) or fields[k] != v
                   for k, v in expected.storage_fields().items())):
        raise ValueError('Structure does not match the source and trusted rules.')
    return expected
