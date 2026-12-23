# Phase 7A.1 — Proposed structured result contract V1

Design only. Names are logical fields for 7A.2, not a published API or existing columns. [Design rationale](7a1-design-decisions.md) · [Examples](7a1-acceptance-cases.md)

## Inputs and ownership

`derive(value, result_kind, lab_test_id, rule_set, parser_version) -> structure`

Use a pure offline function with immutable inputs. Keep the exact accepted `value`, including padding and trailing zeroes. Preserve the existing required, non-whitespace, 255-character limit. Skip unused report rows before parsing. Missing input is not an unavailable observation.

`result_kind` is the operator's classification. Select an approved profile for the specific test on the server. No matching profile means `base:1`, never an inference from a name or `input_type`. A profile is an immutable versioned map of allowed shapes and tokens to codes. Do not derive from mutable labels, patient identity, time, locale or network calls. Archive profiles by key; never reuse a key for changed rules.

## Proposed fields

All are nullable. NULL means absence; no empty strings or sentinel numbers. Use stable ASCII identifiers rather than display labels.

| Field | Representation | Meaning |
| --- | --- | --- |
| `parse_status` | enum | NULL (not attempted), `parsed`, `ambiguous`, `unsupported`, `conflict` |
| `parser_version` | positive integer | Algorithm and normalization version; V1 = 1 |
| `rule_set_key` | string up to 100 characters | Immutable profile identifier including version |
| `parse_reason` | enum | Non-success reason below; never raw text or an exception |
| `structured_kind` | enum | One successful shape below |
| `comparison_operator` | enum | `lt`, `le`, `gt`, `ge` for bounds only |
| `number_text` | canonical decimal string | Exact number or threshold |
| `lower_text`, `upper_text` | canonical decimal strings | Interval endpoints, not reference limits |
| `result_code` | ASCII token up to 64 characters | Profile-scoped category, grade or status |

### State constraints

- Not attempted: every derived field is NULL. This is the only legacy fallback state.
- Every attempt requires parser version and rule key. For `parsed`, reason is NULL and exactly one complete shape is required.
- `ambiguous`: `context_required` or `multiple_matches`. `unsupported`: `syntax`, `precision_limit`, `reversed_range` or `composite`. `conflict`: `classification_mismatch` or `profile_mismatch`. For these states kind and every payload field are NULL.
- An internal failure, unknown version, invalid configuration or illegal combination must abort a write. Never silently repair such a state or treat it as legacy.

### Successful shapes

All payload fields not listed for the selected shape must be NULL.

| `structured_kind` | Required payload | Meaning |
| --- | --- | --- |
| `exact` | `number_text` | One finite decimal |
| `bound` | `number_text`, `comparison_operator` | Threshold, not an exact observation |
| `range` | `lower_text`, `upper_text` | Lower <= upper; never infer inclusivity or collapse equal endpoints |
| `qualitative` | `result_code` | Test-approved category; no numeric rank |
| `ordinal` | `result_code` | Grade; ordering only within the same versioned scale |
| `unavailable` | `result_code` | Explicit status, e.g. `pending` or `not_performed` |
| `text` | none | Explicit free text; `value` is the content |

`Not detected` may be a qualitative observation. Do not map it to unavailable, zero or a generic negative code. Use the unavailable shape rather than an independent flag that could contradict a number. Unprocessed or ambiguous values do not establish availability.

## Ordered decision procedure

1. Validate inputs and profile. On a copy strip outer whitespace, translate Persian and Arabic-Indic decimal digits to ASCII and `≤`/`≥` to `<=`/`>=`. Retain internal spaces except where grammar allows them. No case folding, separator substitution or arbitrary Unicode normalization. Profiles explicitly list accepted token spellings.
2. Explicit `text` produces `text`. Blank classification produces `ambiguous/context_required`. Neither path infers mathematical meaning.
3. For `numeric` and `qualitative`, first refuse a profile-declared composite as `unsupported/composite`. Otherwise generate full-string candidates from exact and bound syntax and approved token mappings. Generate unsigned intervals only when the profile enables them. The base profile permits exact and bound only. Test profiles explicitly list permitted shapes. Never take a numeric prefix.
4. Filter candidates by profile, then classification. `numeric` permits exact, bound and range. `qualitative` permits qualitative and ordinal. Both permit an explicitly mapped unavailable status. Multiple survivors give `ambiguous/multiple_matches`; one proceeds to validation. If candidates existed but none passed the profile, return `conflict/profile_mismatch`; if profile candidates existed but none passed classification, return `conflict/classification_mismatch`.
5. With no initial candidates, reserved non-finite literals `NaN`, `Inf`, `Infinity` (case insensitive, optional sign) give `unsupported/syntax`. An interval without range authority, digits followed by one or more plus signs, or unmapped words (letters and spaces only) give `ambiguous/context_required`. Other malformed input gives `unsupported/syntax`.
6. Validate selected numbers for precision, then endpoint order. Return `unsupported/reversed_range` rather than swapping. Emit only the complete validated state, including version provenance.

## Decimal grammar and exactness

```text
unsigned := [0-9]+(?:\.[0-9]+)?
signed   := [+-]?unsigned
bound    := ('<' | '<=' | '>' | '>=') SPACE* signed
range    := unsigned SPACE* '-' SPACE* unsigned
SPACE    := ASCII space
```

Only a period is a decimal mark. No exponent notation, bare decimal point, `.5`, `5.`, decimal comma or unit suffix in V1. Legacy plotting syntax is not redefined.

Construct `Decimal` from the accepted digit string. Canonicalize using string operations: remove leading plus and redundant integer zeroes, drop trailing fractional zeroes and any now-empty point, and represent signed zero as `0`. Never round, truncate or use a binary float. Permit up to 38 integer digits and 38 fractional places after canonicalization (78 characters with sign and point). A larger value stays raw with `unsupported/precision_limit`. This is a storage proposal, not a clinical or chart range. Compare endpoints as `Decimal`, not strings.

## Enforcement boundary

Use database checks for version presence, allowed enums, shape-specific nullability and mutual exclusion. Write explicit NULL branches: SQL UNKNOWN does not reject a row. Enforce canonical spelling, precision, order, profile membership and source consistency in shared write and model validation. Do not trust a client outcome. Require SQLite round-trip and invalid-shape tests. Never reparse automatically on read, upgrade or catalogue edit. Reprocessing requires a separate authorized, revision-checked and audited workflow.
