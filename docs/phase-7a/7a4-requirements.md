# Phase 7A.4 — Structured result entry previews

Help operators compare a transcription with the source report before saving. The reported value remains authoritative. This phase does not enable structured writes.

## Acceptance criteria

1. A valid standalone entry supports **Preview structure**, **Back to edit** and **Save Lab Result**. Preview is optional. Preserve the source fields and submission token across the round trip. Show form errors rather than a preview for invalid input.
2. **Review results** shows the same preview for each completed report row, including proposed replacement rows. Omit entirely blank rows. Recompute after edits. Keep existing duplicate and replacement confirmations.
3. Display the reported value separately from the normalized representation. Keep inequalities distinct from exact numbers. Explain uncertainty without guessing or classifying a result as normal or abnormal.
4. Preview and edit must not create results, reports, audit events or submission receipts. Reject multiple actions. Explicit save uses the existing authorization, validation and replay controls. Never accept browser-supplied derived fields.
5. Keep parsing offline. No new migrations, dependencies, backfill, stored derivations, clinical advice, PDF changes or history changes.

See the [data contract](7a4-data-contract.md), [decisions](7a4-design-decisions.md), [validation](7a4-validation.md) and [changelog](7a4-changelog.md).
