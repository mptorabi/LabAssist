# Phase 6C.4 — Changelog

Base: `a6a2ae78049e2cc0b7d691436b076be55c308a11` (Phase 6C.3).

- Added a dedicated result void permission, confirmation page, atomic service, audit action and patient archive.
- Marked retained records and blocked post-void correction. Scoped active views, chart inputs, date checks, sparse duplicate comparisons and PDF exports.
- Added synthetic regression coverage in `labs/test_result_voiding.py` and a manual validation plan.
- Schema: `core.0002_recordaudit_void` extends audit choices; `labs.0012_result_voiding` adds a nullable timestamp and model permission. No data migration, deletion, dependency upgrade or automatic user grant.

## Deployment

Validate in isolation first. Stop the application, verify a protected backup and restore procedure, deploy the matching code, review the migration plan, migrate and verify the new permission before resuming use. Assign `Can void a lab result` only to designated reviewers. Grant neither delete nor general administrative rights for this task. Reopen stale browser pages. See `docs/backup-restore.md` for backup handling.
