# 7B.3 — Changelog

Base: 7B.2, master `425a1de` (PR #24).

## Added

- `labs/reference_ranges.py`: versioned extraction of reported numeric limits, qualitative references and conditional alternatives.
- `labs/reference_evaluation.py`: unique selection and exact, read-only comparison using existing measurement and unit checks.
- `labs/migrations/0016_reference_review.py`: nullable JSON `reference_review` and optional `laboratory_flag`. No data migration.
- Shared `_reference.html`, aggregate `summarize_references` command and synthetic reference and migration suites.

## Changed

- Single and report forms, previews and detail pages separate reported flags from calculated positions.
- Audited creation and correction maintain reference snapshots; review proofs include patient context. Earlier confirmation forms must be reopened.
- README covers upgrade, focused checks and phase documentation.

## Upgrade and recovery

Follow the [upgrade guide](../upgrades.md#upgrade-from-7b2). No new dependency, catalogue import, permission or conversion rule. Back up SQLite with the server stopped. Rehearse on a disposable copy. If recovery is necessary, stop writes, preserve the failed copy and restore the pre-upgrade database and matching code together. Reconcile any later entries separately. Do not reverse the migration to preserve new flags or reviews.
