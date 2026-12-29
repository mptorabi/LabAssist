# 7B.2 — Validation record

**Validation completed.** Automated checks, the focused unit
conversion suite, the full regression suite and manual browser
acceptance were executed and verified by the project maintainer
using synthetic test data.


- Execution date: 2026-12-29
- Full suite total (including focused tests): 618
- Candidate: LabAssist 7B.2 — Unit Conversion Engine
- Django system check: **PASS**
- Migration drift and pending migrations on fully migrated 7B.1: **PASS** — no changes
- Focused suite (`labs.test_unit_conversion`): **PASS**
- Full regression suite: **PASS** — 0 failures, 0 errors
- Manual browser acceptance: **PASS**

## Traceability and manual acceptance

Use synthetic records only. Run the [validation commands](../../README.md#validation). Test names below belong to `labs.test_unit_conversion`.

| ID | Automated coverage | Browser acceptance | Outcome |
| --- | --- | --- | --- |
| B2-01 | `test_reference_and_round_trip`, `test_read_only_and_corrections` | Preview 13.5 g/dL as 135 g/L and a separate 135 g/L as 13.5 g/dL. Reset and verify original value, unit, reference range and revision. | PASS |
| B2-02 | `test_registry_rejects_conflicts`, `test_analyte_and_direction_are_explicit`, `test_same_units_do_not_grant_permission`, `test_access_and_target_tampering` | Try MCHC, glucose, duplicate targets, wrong patient and unauthorized access. Confirm no derived output. | PASS |
| B2-03 | `test_unsupported_and_damaged`, `test_same_units_do_not_grant_permission` | Review a bound, interval, qualitative result, unknown unit and legacy row. Check the reason and unchanged source. | PASS |
| B2-04 | `test_precision_boundaries`, `test_reference_and_round_trip` | Compare exact and displayed products at half-even ties, zero and tiny nonzero values in both directions. | PASS |
| B2-05 | `test_read_only_and_corrections`, `test_retired_rows` | Expand the calculation. Correct the source in another tab and reload. Confirm current revision and direction. Void or replace and verify suppression. | PASS |

Keep logs private. This record does not authorize changes to the primary database or approval of additional clinical rules.
