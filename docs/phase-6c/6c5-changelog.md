# Phase 6C.5 — Changelog

Base: `69c78ae` (Phase 6C.4 — Result Voiding).

- Added whole-report replacement to the existing patient report workflow, with source review, explicit confirmation, history navigation and a dedicated permission.
- Added `core.0003_recordaudit_replace` and `labs.0013_report_replacement`. Run `migrate` before serving this code. Grant replacement only to designated reviewers; existing groups are not modified.
- Integrated replacement with one-time submissions, similarity checks, result voiding, corrections, PDF access and date checks.
- Added `labs.test_report_replacement` and phase documentation. No new dependencies or catalogue changes.

See [validation](6c5-validation.md) for pending checks and [data contract](6c5-data-contract.md) for permissions and migration effects.
