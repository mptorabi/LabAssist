# 7B.1 validation record

**PASSED — automated tests, system check, migration and manual browser acceptance.** Results are based on the operator's local run. This record does not authorize an upgrade of the primary database.

- Execution date: 2026-12-28
- Candidate: LabAssist 7B.1 (local commit SHA not reported)
- Environment: Windows, PowerShell, `.venv`
- Python / Django / SQLite: 3.14.6 / 5.2.18 / 3.50.4
- Focused tests: all new tests passed; no separate run count reported.
- Full suite: **609 tests passed in 40.023 seconds**.
- Failures / errors: 0 / 0. Skips were not separately reported.
- Evidence: operator's execution summary and runtime version output. Keep detailed logs private.
- Manual acceptance: PASSED in the browser by the local operator.
- Merge decision: pending pull request review.

## Requirements traceability

The automated tests below passed as part of the reported suite. The final column describes the manual scenarios; browser acceptance was reported as a whole, not as individual observations.

| ID | Automated evidence | Manual review scenario |
| --- | --- | --- |
| B1-01 | `labs.test_units.RegistryTests.test_exact_spellings_only`, `UnitStorageTests.test_raw_round_trip_and_no_inferred_identity` | Enter all three mu spellings, spaces and a case variant. Compare source and identity after reload. |
| B1-02 | `RegistryTests.test_conflicts`, `test_complete_policy_and_advisory_fit`, `UnitStorageTests.test_reject_injection_and_detect_damage` | Compare blank, U, local text, unexpected seconds for Creatinine and blank INR. Check separate identity and fit messages. |
| B1-03 | `UnitEntryTests.test_mixed_report_isolated_rows`, `test_single_stale_unit_and_rules` | In a browser choose a suggestion beside a manually entered custom row. Check both rows after edit, confirmation and reload. |
| B1-04 | `UnitStorageTests.test_correction_stale_and_rollback`, `labs.test_report_replacement.ReplacementTests.test_replacement_keeps_retired_unit_review_separate`, `labs.test_submissions`, `core.test_permissions_review` | Use two tabs, replay and attempt unauthorized direct access. Inspect audit, retired row visibility and successor independence. |
| B1-05 | `labs.test_unit_migration.UnitMigrationTests`, `UnitStorageTests.test_inventory_and_legacy_edits_do_not_reprocess` | Compare a restored 7A.8 copy before upgrade, after upgrade and after inventory. Check old detail, PDF, audit and chart separation. |

Unqualified test classes above are in `labs.test_units`.

## Execution record

- Django system check: **PASSED**. No system errors reported.
- Phase 7B.1 migration (`labs.0015_unit_review`): **PASSED**. The database target was not specified.
- Focused tests and full regression suite: **PASSED**. The full suite total includes the new tests.
- Manual browser acceptance: **PASSED**. No defects reported.

### Operational checks not separately documented

Before upgrading the primary database, verify the following on a private, restored copy using the [validation instructions](../../README.md#validation):

- Confirm backup recovery and capture a baseline snapshot.
- Check for migration drift and review the plan. On a fully migrated 7A.8 database, expect only `labs.0015_unit_review`. Confirm no pending migrations after upgrade. Verify a clean installation separately.
- Compare ordered source rows, raw units, links, revisions, audit records and existing structured data. The new field should remain NULL on untouched historical rows.
- Reconcile the unit inventory and check SQLite integrity and foreign keys.

Keep patient data, local secrets, backups and real inventory counts out of the repository.
