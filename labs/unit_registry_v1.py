"""Explicit spelling identities. Never use these keys to convert or pool values."""
from dataclasses import dataclass
from types import MappingProxyType

VERSION = 'units:1'
AMBIGUOUS = frozenset({'U', 'IU', 'm', 'M'})


@dataclass(frozen=True)
class Unit:
    key: str
    symbol: str
    family: str
    aliases: tuple = ()


DEFINITIONS = (
    Unit('umol_l', 'µmol/L', 'amount concentration', ('μmol/L', 'umol/L')),
    Unit('mmol_l', 'mmol/L', 'amount concentration'),
    Unit('nmol_l', 'nmol/L', 'amount concentration'),
    Unit('pmol_l', 'pmol/L', 'amount concentration'),
    Unit('mg_dl', 'mg/dL', 'mass concentration'),
    Unit('g_dl', 'g/dL', 'mass concentration'),
    Unit('g_l', 'g/L', 'mass concentration'),
    Unit('ng_dl', 'ng/dL', 'mass concentration'),
    Unit('ug_dl', 'µg/dL', 'mass concentration', ('μg/dL', 'ug/dL')),
    Unit('pg_ml', 'pg/mL', 'mass concentration'),
    Unit('pg', 'pg', 'mass'), Unit('fl', 'fL', 'volume'),
    Unit('percent', '%', 'proportion'), Unit('l_l', 'L/L', 'volume ratio'),
    Unit('mmol_mol', 'mmol/mol', 'amount ratio'),
    Unit('meq_l', 'mEq/L', 'equivalent concentration'),
    Unit('u_l', 'U/L', 'activity concentration'),
    Unit('miu_l', 'mIU/L', 'international units per volume'),
    Unit('uiu_ml', 'µIU/mL', 'international units per volume', ('μIU/mL', 'uIU/mL')),
    Unit('count9_l', '10^9/L', 'count concentration', ('x 10(9)/L',)),
    Unit('count12_l', '10^12/L', 'count concentration'),
    Unit('count3_ul', '10^3/µL', 'count concentration', ('10^3/μL', '10^3/uL')),
    Unit('count6_ul', '10^6/µL', 'count concentration', ('10^6/μL', '10^6/uL')),
    Unit('second', 's', 'time'),
)


def build_registry(definitions):
    names, keys = {}, set()
    for unit in definitions:
        if (not isinstance(unit.key, str) or not unit.key.isidentifier() or unit.key in keys
                or not isinstance(unit.family, str) or not unit.family.strip()
                or not isinstance(unit.aliases, tuple)):
            raise ValueError(f'Invalid or duplicate unit definition: {unit.key!r}')
        keys.add(unit.key)
        for name in (unit.symbol, *unit.aliases):
            if not isinstance(name, str) or not name or len(name) > 100 or name.strip() != name:
                raise ValueError(f'Invalid unit spelling: {name!r}')
            if name in names or name in AMBIGUOUS:
                raise ValueError(f'Conflicting unit spelling: {name!r}')
            names[name] = unit
    return MappingProxyType(names)


REGISTRY = build_registry(DEFINITIONS)


def resolve(raw):
    if not isinstance(raw, str) or len(raw) > 100:
        raise ValueError('Expected a reported unit string of at most 100 characters.')
    name = raw.strip()
    if not name:
        return 'missing', None
    if name in AMBIGUOUS:
        return 'ambiguous', None
    unit = REGISTRY.get(name)
    return ('known', unit) if unit else ('unknown', None)
