# Phase 7A.2 — Storage contract V1

The [7A.1 shape and reason tables](7a1-data-contract.md) define the supported vocabulary. `value` is authoritative transcription. Neither `result_kind` nor catalogue `input_type` is derived from it.

All ten columns are nullable, non-editable and have no default. Absence is SQL NULL, never an empty token.

- Unprocessed: all ten NULL. Omit these keys from audit snapshots only in this state.
- Attempt: `parser_version` = 1, `rule_set_key` up to 100 ASCII characters (identifier followed by colon and a positive decimal version), `parse_status` required.
- `ambiguous`, `unsupported` or `conflict`: matching `parse_reason` only; no kind or payload.
- `parsed`: no reason. `structured_kind` selects exactly one payload: `exact` uses `number_text`; `bound` also requires `comparison_operator` (`lt`, `le`, `gt`, `ge`); `range` uses `lower_text` and `upper_text`; `qualitative`, `ordinal` and `unavailable` use `result_code` (ASCII identifier, up to 64 characters); `text` has no payload. Unused fields are NULL.

Decimal text permits 38 integer digits and 38 fractional places, no exponent, leading plus, redundant zeros or negative zero. The optional minus and point bring the maximum to 78 characters. Endpoints are unsigned and ordered numerically, with equality permitted. No float conversion, rounding or text normalization is performed.

Numeric classification admits exact, bound and range; qualitative admits category and ordinal. Both admit unavailable. Explicit text admits text only. The base:1 profile admits exact, bound and explicit text only. Other key syntax does not establish profile authorization. No raw-to-payload correspondence or code membership is inferred in this phase.
