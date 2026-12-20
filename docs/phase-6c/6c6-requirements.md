# Phase 6C.6 — Permissions & Audit Review

Baseline: `fd1af59` (6C.5). Applies to the Django application, not direct database access.

## Acceptance criteria

1. A clinical reader can see record status and revision without receiving historical snapshots, creator, event actor or stored reasons. Pagination cannot override this decision. Do not query RecordAudit for restricted readers.
2. Review requires `core.view_recordaudit` in addition to the applicable clinical read permissions. A linked result also requires report visibility for review. A reviewer cannot change a record by virtue of review access.
3. A permitted editor can correct without history access. Require the same clinical read prerequisites in attributed create/correct services as in the supported forms. Preserve audit writes, reason validation, revision checks and rollback semantics.
4. Preserve separate void and replacement permissions. Neither operation grants audit access. Preserve clinical warnings for archived records.
5. Enforce permissions on direct URLs. Scope child lookups to the patient; prevent mixed-patient report detail rendering. Mark clinical HTML responses non-cacheable.
6. Keep clinical admin read-only, including for superusers. Staff status and model change permissions must not bypass clinical review requirements. Do not register audit events or reports in admin.
7. No migration, automatic grant, new role, backfill or change to medical interpretation.

See the [permission matrix](6c6-data-contract.md), [design notes](6c6-design-decisions.md) and [validation plan](6c6-validation.md).
