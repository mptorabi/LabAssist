# 7B.3 — Validation record

Validation completed by the maintainer on the local Windows
environment using synthetic test data. Automated regression,
migration rehearsal and manual acceptance checks passed.


- Execution date: 2026-12-29
- Full suite total (including focused tests): 630
- Candidate: LabAssist 7B.3 — Reference Ranges & Evaluation
- Django system check and migration drift: **PASS**
- Fully migrated 7B.2 → `labs.0016_reference_review` only; no pending migrations afterward: **PASS**
- Focused suites `labs.test_references` and `labs.test_reference_migration`: **PASS**
- Full regression suite: **PASS** — 0 failures, 0 errors
- Manual browser acceptance: **PASS**

## Traceability and acceptance

Use synthetic records only. Follow the [validation commands](../../README.md#validation). Unless specified, use numeric CBC_HGB in g/dL. Check original text and reasons on both preview and detail.

| ID | Automated cases | Manual acceptance | Outcome |
| --- | --- | --- | --- |
| B3-01 | `test_localized_signed_bounds_and_context`, `test_boundaries` | With 5, verify `<5` and `[4,5)` are above, `≤5` within and `>5` below. Inspect extracted limits. | PASS |
| B3-02 | `test_uncertain_sources`, `test_not_numeric_or_uncertain` | Try `10-4`, `Negative`, `see appendix`, `1-2;3-4` and a threshold result. No numeric position; retain source. | PASS |
| B3-03 | `test_unique_selection_at_observation`, `test_report_permissions_and_retirement`, `test_report_review_and_permission_boundary` | Female, born 2000-01-02: `20-99 years: <4;female & 0-19 years: <6` selects #2 on 2020-01-01 and #1 next day. Check overlaps and missing fasting facts. Restrict report access and verify laboratory-dependent selection is withheld. | PASS |
| B3-04 | `test_exact_product_and_units` | Verify 0.12345 against `≤1.234 g/L` is above using 1.2345, not a rounded value. Try `<6 s` for incompatibility and explicitly unitless COAG_INR 5 against `<6` for within. | PASS |
| B3-05 | `test_audit_and_corrections`, `test_single_review_and_stale_context`, `test_drift_and_private_inventory`, `test_upgrade_preserves_history_and_inventory` | Enter 14, `12-16`, flag H. Change birth date between preview and confirmation; require renewed review. Correct range to `<14`, inspect revisions and unchanged flag. Void or replace and verify suppression. | PASS |

## Migration rehearsal

On an isolated synthetic 7B.2 copy, compare raw fields, revisions, report links and audit history before and after upgrade. Old rows must be unreviewed with empty flags. Check `summarize_references` totals twice on unchanged data; no identifiers or source strings. Confirm a fresh installation migrates to the same leaf. Keep logs and inventory output private.
