# Phase 6C.6 — Changelog

Base: `fd1af59f53d50f1b2ef17b013cfafa50d8b81b81`.

- Centralized clinical view/entry prerequisites and enforced them in attributed writes. Kept existing URL names and paths. Internal `correction_view` now takes only the model.
- Separated event review from record visibility and editing. Restricted creator, reason, actor and JSON snapshots; adjusted voided-result guidance.
- Tightened read-only clinical admin access. Staff users may lose admin visibility; prefer application pages over broadening grants.
- Extended clinical response cache controls and rejected cross-patient result links on report detail.
- Added `core.test_permissions_review` and strengthened the existing void reason regression in `labs.test_result_voiding`.

No model, migration, dependency, catalog, configuration or permission-data changes. No automatic changes to users, groups or event rows. Existing 6C.5 migrations are prerequisites. See [validation](6c6-validation.md) before release.

## Rollback

Stop the service and restrict access. Restore the prior code using a reviewed Git revert or a clean baseline worktree. No schema downgrade is needed for 6C.6. Review any manual group changes separately. The earlier code exposes history more broadly; keep access restricted until a fix is available. Do not overwrite a current database with an older backup for a code-only rollback.
