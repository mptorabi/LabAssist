# Phase 6C.4 — Result voiding requirements

- Void one standalone or report-linked result that must no longer be used. This is distinct from correcting a transcription and does not establish clinical validity.
- Require an authenticated, authorized reviewer, a specific patient/result pair, the current revision, explicit confirmation and a nonblank reason. GET must never mutate data.
- Keep the original result, attribution, relationships, report, siblings, submission receipts and earlier audit events. No hard delete, undo, replacement or report-level void in this workflow.
- Atomically append one audit event. Concurrent corrections, stale approvals, replay and failed audit writes must not leave partial state.
- Distinguish historical inspection from active use. Retained results must be clearly marked and read-only. Never use a voided result as an active observation, including previous values in new PDF exports.
- Preserve existing access boundaries. This feature does not introduce per-patient staff assignments or retrospective redaction of files already exported.
