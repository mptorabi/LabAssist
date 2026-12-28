"""Advisory unit review, independent of numeric parsing and plot eligibility."""
import hashlib
import json
from types import MappingProxyType

from .bundled_catalog import BUNDLED_TESTS
from .unit_registry_v1 import DEFINITIONS, REGISTRY, VERSION, resolve

RULES = 'suggestions:1'
CATALOG = MappingProxyType({item.code: item for item in BUNDLED_TESTS})
BY_KEY = {u.key: u for u in DEFINITIONS}


def policy(item):
    if item is None:
        return 'custom', ()
    if item.code == 'COAG_INR':
        return 'unitless', ()
    if item.suggested_units:
        return 'suggested', tuple(REGISTRY[name].key for name in item.suggested_units)
    if item.code in ('COAG_PT', 'COAG_APTT', 'HEM_ESR'):
        return 'review', ()
    return 'no_rule', ()


COVERAGE = MappingProxyType({code: policy(item) for code, item in CATALOG.items()})


def suitability(status, key, coverage, expected):
    if coverage == 'unitless':
        return 'not_applicable' if status == 'missing' else 'unexpected'
    if coverage != 'suggested':
        return coverage
    if status != 'known':
        return 'unchecked'
    return 'listed' if key in expected else 'unexpected'


def stamp(raw, test_id, fields):
    payload = json.dumps([raw, test_id, fields], sort_keys=True, allow_nan=False)
    return hashlib.sha256(payload.encode()).hexdigest()


def review_unit(test, raw):
    status, unit = resolve(raw)
    item = CATALOG.get(test.code)
    if item and item.name != test.name:
        coverage, expected = 'review', ()
    else:
        coverage, expected = policy(item)
    key = unit.key if unit else None
    fields = dict(registry=VERSION, rules=RULES, code=test.code, coverage=coverage,
                  expected=list(expected), status=status, key=key,
                  symbol=unit.symbol if unit else None, family=unit.family if unit else None,
                  fit=suitability(status, key, coverage, expected))
    return dict(fields, stamp=stamp(raw, test.pk, fields))


def stored_review(raw, test_id, data):
    """Read snapshots without resolving source text or querying today's catalogue."""
    if data is None:
        return None
    invalid = {'invalid': True}
    if not isinstance(data, dict) or set(data) != {
        'registry', 'rules', 'code', 'coverage', 'expected', 'status', 'key', 'symbol',
        'family', 'fit', 'stamp',
    }:
        return invalid
    fields = data.copy()
    checksum = fields.pop('stamp')
    try:
        if checksum != stamp(raw, test_id, fields):
            return invalid
    except (TypeError, ValueError, RecursionError):
        return invalid
    status, key = data['status'], data['key']
    coverage, expected = data['coverage'], data['expected']
    if (data['registry'] != 'units:1' or data['rules'] != 'suggestions:1'
            or not isinstance(data['code'], str) or not data['code']
            or status not in ('missing', 'known', 'unknown', 'ambiguous')
            or coverage not in ('custom', 'suggested', 'unitless', 'review', 'no_rule')
            or not isinstance(expected, list) or bool(expected) != (coverage == 'suggested')
            or any(not isinstance(k, str) or k not in BY_KEY for k in expected)
            or (key is not None and (not isinstance(key, str) or key not in BY_KEY))
            or (key is not None) != (status == 'known')
            or data['fit'] != suitability(status, key, coverage, expected)):
        return invalid
    unit = BY_KEY.get(key)
    if (data['symbol'], data['family']) != ((unit.symbol, unit.family) if unit else (None, None)):
        return invalid
    return data
