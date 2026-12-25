# Phase 7A.5 — Data contract

## Source and outcome

`value` remains authoritative. Transcription whitespace, digits, operators and precision are independent of canonical number strings. Only `value`, `result_kind` and `lab_test_id` feed the existing V1 base parser. No unit conversion or interpretation is performed. A stored outcome uses the ten columns in [FIELDS](../../labs/structured_schema_v1.py). V1 stores integer `parser_version=1` and `rule_set_key=base:1`.

- `parsed`: the base shapes are `exact`, `bound` and explicit `text`. A bound includes an operator, never an exact measurement. For example `  ≤۱۲.۵۰  ` with numeric classification retains the original source and stores `le` and `12.5`.
- `ambiguous`, `unsupported` or `conflict`: retain the status and reason, with null kind and payload. A blank classification is not an implicit numeric declaration.
- All ten null: no attempt. An unrelated correction must not upgrade this state. Historical audit events may omit these keys. Attempted snapshots include every key, even cleared nulls.

## Lifecycle

| Event | Storage and audit |
| --- | --- |
| Preview, review or edit form | No write or receipt. A proof is not a payload. |
| Audited create | Reject caller-populated columns. Recompute and verify before model validation; log the persisted source and outcome. |
| Changed value or classification | Claim active revision, capture before, replace every derived column, validate, persist all changes and record after. |
| Metadata-only correction | Retain prior outcome including provenance or absence. No-op rejection rolls back the claim. |
| Void | Preserve source and outcome in place and in both snapshots. |
| Report replacement | Commit new header, independently derived rows, retirement, link, receipt and audits together. Prior voids remain historical. |
| Failure | Abort the transaction. Do not silently convert a parser exception to an uncertainty status. Reload persisted objects after rollback. |

The contract covers supported application writers. Direct ORM saves, bulk updates and raw SQL are not derivation APIs. No read-time parsing, migration or background job is introduced.
