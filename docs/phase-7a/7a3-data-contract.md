# Phase 7A.3 — Parser V1 data contract

[Requirements](7a3-requirements.md) · [V1 grammar and decision order](7a1-data-contract.md) · [Storage](7a2-data-contract.md)

## Python API

Use `labs.structured_parser` in the configured project. The parser does not resolve identities, load rules or persist results.

```python
from labs.structured_parser import derive, verify_structure

raw = '  ≤ ۰۰۵.۲۰  '
result = derive(raw, 'numeric', 7)
assert result.value == raw
assert (result.structured_kind, result.comparison_operator, result.number_text) == ('bound', 'le', '5.2')
snapshot = result.storage_fields()
assert verify_structure(raw, 'numeric', 7, snapshot) == result
```

`derive(value, result_kind, lab_test_id, rule_set=None, parser_version=1)` returns a frozen `Derivation`. Supply a nonblank string up to 255 characters without NUL, an explicit `numeric`, `qualitative`, `text` or empty-string classification, and a positive integer test ID. Skip unused entry rows before calling. Invalid inputs, mismatched test IDs and unknown versions raise `ValueError`, not an attempt status. A storage validation failure is an error, never a fallback to a legacy state.

`None` selects `base:1` (exact and bound). A trusted caller may supply `RuleSet(key, lab_test_id, shapes, tokens=(), composites=frozenset())`. Use a non-reserved versioned key, a frozenset of allowed candidate shapes, an immutable tuple of `(normalized spelling, coded shape, code)` tuples and a frozenset of declared composite spellings. A composite-only profile may have no shapes. Demo rules are test fixtures, not approved catalogue data. Do not accept profiles from request data or reuse keys for changed definitions.

## Output

The source triple is kept apart from the ten keys returned by `storage_fields()`. Every call returns a detached dict with `parser_version`, `rule_set_key`, `parse_status`, `parse_reason`, `structured_kind`, `comparison_operator`, `number_text`, `lower_text`, `upper_text` and `result_code`. Absence is `None`, never an empty payload string.

- `parsed`: no reason. Exact has a number, bound has an operator and number, range has ordered endpoints, qualitative/ordinal/unavailable have a scoped code, text has no payload. Other fields are null.
- `ambiguous`: `context_required` or `multiple_matches`.
- `conflict`: `profile_mismatch` or `classification_mismatch`.
- `unsupported`: `syntax`, `composite`, `precision_limit` or `reversed_range`.

All non-success attempts leave kind and payload null. An all-null structure means not attempted and is never returned by the parser.

`verify_structure(value, result_kind, lab_test_id, fields, rule_set=None, parser_version=1)` re-derives and compares the complete dict, including nulls and types. It returns the fresh result or raises `ValueError` on mismatch. Equivalent transcriptions can yield identical fields; this comparison cannot authenticate the original transcription, operator, test ID or revision. Obtain those independently from trusted state.
