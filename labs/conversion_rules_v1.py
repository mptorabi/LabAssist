"""Versioned, directional rules. Catalogue suggestions alone grant no conversion."""
import re
from dataclasses import dataclass
from decimal import Decimal
from types import MappingProxyType

from .unit_review import BY_KEY, COVERAGE

VERSION = 'conversion:1'
SI = 'BIPM SI Brochure, 9th ed., sections 3 and 4 (deci, litre)'


@dataclass(frozen=True)
class Rule:
    identifier: str
    code: str
    source: str
    target: str
    factor: Decimal
    reference: str
    kind: str = 'scale'

    @property
    def symbol(self):
        return BY_KEY[self.target].symbol


# Only reviewed directions belong here. Never infer reciprocals or paths.
ACTIVE = (
    Rule('HGB-DL-L:1', 'CBC_HGB', 'g_dl', 'g_l', Decimal('10'), SI),
    Rule('HGB-L-DL:1', 'CBC_HGB', 'g_l', 'g_dl', Decimal('0.1'), SI),
)


def index_rules(rules):
    indexed = {}
    identifiers = set()
    for rule in rules:
        key = (rule.code, rule.source, rule.target)
        _, expected = COVERAGE.get(rule.code, (None, ()))
        if (not re.fullmatch(r'[A-Z][A-Z0-9-]*:[1-9][0-9]*', rule.identifier)
                or rule.identifier in identifiers or key in indexed
                or not rule.reference.strip() or rule.source == rule.target
                or rule.source not in expected or rule.target not in expected
                or not isinstance(rule.factor, Decimal) or not rule.factor.is_finite()
                or rule.factor <= 0 or len(rule.factor.as_tuple().digits) > 20
                or abs(rule.factor.as_tuple().exponent) > 20):
            raise ValueError('Invalid or duplicate direct conversion rule.')
        families = (BY_KEY[rule.source].family, BY_KEY[rule.target].family)
        if rule.kind == 'scale':
            compatible = families[0] == families[1]
        elif rule.kind == 'analyte':
            compatible = set(families) == {'mass concentration', 'amount concentration'}
        else:
            compatible = False
        if not compatible:
            raise ValueError('Incompatible conversion rule.')
        identifiers.add(rule.identifier)
        indexed[key] = rule
    return MappingProxyType(indexed)


RULES = index_rules(ACTIVE)
