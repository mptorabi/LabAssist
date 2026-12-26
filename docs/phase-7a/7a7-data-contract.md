# 7A.7 — Data contract

`summarize_result_structure` emits one JSON object. The default `active` (voided_at is null) and `voided` (otherwise) objects have identical keys and nonnegative integer counts, including zeros. Count LabResult rows, not reports, patients or inferred components. Use the default database and clear model ordering. Read only voided_at, result_kind and V1 storage fields. No joins or source transcription are needed. Derived fields can themselves be sensitive and must not be logged.

## Reconciliation

Within each group `total = unprocessed + parsed + ambiguous + unsupported + conflict + invalid`.

- `unprocessed`: V1 storage is entirely absent. This is a storage state, not proof of record age.
- `parsed`, `ambiguous`, `unsupported`, `conflict`: the stored status only after V1 validation, without recomputing from the source. A parsed text result need not be numeric.
- `invalid`: nonempty storage rejected by V1 validation, including incomplete or unrecognized versions. Do not treat as legacy or silently downgrade. Database read failures are not validation errors; discard an incomplete run.

Two overlapping counters are excluded from the sum. `unclassified` means result_kind is the empty string, independent of storage. `declared_composite` is the subset of valid unsupported rows with reason `composite`. It does not estimate how many strings resemble composites. A zero here does not rule out multi-component text.

## Optional reason breakdown

`--by-reason` adds `reasons` under each lifecycle group without changing the default counters. The keys are fixed by `labs.structured_schema_v1.REASONS`, including unused codes with count zero:

- `ambiguous`: `context_required`, `multiple_matches`.
- `unsupported`: `syntax`, `precision_limit`, `reversed_range`, `composite`.
- `conflict`: `classification_mismatch`, `profile_mismatch`.

For each of these statuses, the sum of the corresponding reason counts equals its status count in the same group. `reasons.unsupported.composite` equals `declared_composite`. Invalid storage cannot contribute to a reason. No free-form keys, source values or identifiers may be emitted. Without the flag, `reasons` is absent.

## Historical invariants

The recorded value and classification remain authoritative. No source edits, status updates, audit events or revision increments during inventory. Metadata-only correction leaves legacy storage absent; an explicit audited source change follows the existing derivation path for the affected result only. Voiding preserves storage and separates the row from active totals. Report replacement does not transfer old interpretations to new rows. History, comparison, plot gating and PDF retain [7A.6](7a6-data-contract.md) semantics.
