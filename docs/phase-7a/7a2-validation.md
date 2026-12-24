# Phase 7A.2 — Validation record

**Automated checks: PASS (operator-reported). Manual review: pending.** Evidence: Windows PowerShell output supplied by the operator. Not independently verified. Results refer to the tested working tree before commit.

Base: `876763d` · Operator: [name] · Run date/time: [date and zone]

Windows [version] · Python [version] · Django [version] · SQLite [version] · Migration target: [environment, no patient identifiers]

## Automated evidence

| Command (`python manage.py …`) | Reported result |
| --- | --- |
| `check` | PASS — no issues, none silenced |
| `makemigrations --check --dry-run` | PASS — no changes detected |
| `migrate --plan` | Only labs.0014_structured_result_storage; ten columns and labs_result_structure_v1 |
| `migrate` | labs.0014_structured_result_storage applied OK |
| `migrate --check` | No output or errors reported |
| `test labs.test_structured_storage labs.test_structured_migration -v 2` | PASS — 9 tests in 0.858 s, including synthetic legacy upgrade on an in-memory SQLite test database |
| `test` | PASS — 550 tests in 46.183 s, including the focused tests; no failures, errors or skips reported |

Initial discovery failed because both test modules were missing from the checkout. The operator added the package files and reran discovery successfully. No code fix was reported.

## Manual acceptance — use synthetic records only

- Standalone and grouped entry; raw values retained and all derived columns NULL: PENDING [observations].
- Correction, void, replacement, replay and access controls: PENDING [observations].
- History, comparison, charts and PDF unchanged: PENDING [observations].

Parser accuracy, backfill and new controls: N/A. Production deployment is not certified by this record.

Decision: pending manual review. Sign-off: [operator and date].
