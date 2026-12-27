# Phase 7A.8 — Cross-workflow data contract

This consolidates the [original contract](7a1-data-contract.md) without extending V1.

- **Entry:** `value` retains the reported text; `result_kind` records the user's classification. The catalogue and preview do not overwrite either. For numeric `<0007.500`, the derived bound is `lt` with `number_text` of `7.5`. It is not an exact measurement.
- **Confirmation:** derive on the server from validated source fields. A successful submission produces one receipt. Replaying it must not add observations, reports or audit events. Preview alone writes none of these.
- **Correction:** changing value or classification replaces the complete interpretation. Ambiguous, unsupported and conflict outcomes retain provenance and reason but no structured kind or payload. Metadata-only edits must not populate legacy structure. Audit snapshots preserve the transition.
- **Retirement:** a void moves one observation from active to voided, keeping its original content. A replacement must not modify an already voided child. A changed source invalidates the previous review.
- **Reads:** legacy rows have all V1 fields null. Their existing eligibility rules still apply. Stored exact numbers must agree with source decimals and meet the existing grouping and minimum-point rules. PDF shows source rather than the preview. Access to a current value does not imply access to old snapshots.
- **Inventory:** within each group, total equals unprocessed + parsed + ambiguous + unsupported + conflict + invalid. Reason counts reconcile separately for each refused status. Unclassified and declared-composite counts overlap those states. No identifiers or reported text belong in the output.

See [persistence](7a5-data-contract.md), [read surfaces](7a6-data-contract.md) and [legacy inventory](7a7-data-contract.md) for implementation-specific boundaries.
