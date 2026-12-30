# 7B.4 — Validation record

Validation completed by the maintainer on the local Windows
environment using synthetic test data. Automated regression,
manual acceptance, performance checks and backup restoration
rehearsal passed.


- Execution date: 2026-12-31
- Full suite total (including focused tests once): 638
- Candidate: LabAssist 7B.4 — Unified Comparison, Trends & Reporting
- System check, migration drift and empty plan on fully migrated 7B.3: PASS
- Focused suites and full regression: PASS — 0 failures, 0 errors
- Synthetic browser and PDF acceptance: PASS
- Backup integrity, isolated restore and rollback rehearsal: PASS

## Evidence and acceptance

Use the [README commands](../../README.md#validation) with a disposable database. Test methods below are in `labs.test_trends.TrendTests`. Never commit patient data, private counts, logs, PDFs or secrets.

| ID | Automated coverage | Manual acceptance | Expected outcome |
| --- | --- | --- | --- |
| B4-01 | `test_common_axis_and_provenance` | Same patient, Blood and Site B4, three dated numeric CBC_HGB results: 13.5 g/dL, 142 g/L, 14.8 g/dL. Switch from recorded to g/dL and back. Verify 2 then 3 points, 14.2, original 142 and rule HGB-L-DL:1. | PASS |
| B4-02 | `test_identity_and_context_boundaries` | Change specimen, lab or test; try a standalone result. Confirm no cross-group points. | PASS |
| B4-03 | `test_ranges_and_non_points`, `test_converted_axis_does_not_relabel_recorded_range` | Compare 142 g/L against <140 with flag L and 143 g/L against 120-160. Verify above/within independently, preserve L. Try <5, 1–2 and qualitative text. Check a shared unconverted range on a converted axis. | PASS |
| B4-04 | `test_pdf_scope_and_materialized_render` | Compare same settings in History, Comparison and optional PDF including earlier results. Check the default PDF separately for absence of derived values. | PASS |
| B4-05 | `test_retired_and_inconsistent_links`, `test_access_and_bad_units` | Restrict report access; check hidden labels, denied PDF and conditional references. Void and replace synthetic data. Check invalid and repeated units. | PASS |
| B4-06 | `test_query_growth`, `labs.test_reference_migration` | Record synthetic query counts and timings below. Check the restored baseline before and after the source-only update. | PASS |

## B4-06 measurements

B4-06 history rows=10 queries=5 elapsed_ms=27.63

B4-06 comparison rows=10 queries=6 elapsed_ms=33.25

B4-06 history rows=200 queries=5 elapsed_ms=125.35

B4-06 comparison rows=200 queries=6 elapsed_ms=137.94

## Recovery and upgrade

Follow [backup and restore](../backup-restore.md). Verify a disposable copy, required tables, login and recent records privately on matching 7B.3 code. With the server stopped, rehearse the code update on an isolated copy: `migrate --plan` must be empty and `migrate --check` must succeed. Compare stored source, revisions and audit history before/after read-only review. Return to the baseline source and verify access without reversing migrations. Record only the outcome, never patient details.
