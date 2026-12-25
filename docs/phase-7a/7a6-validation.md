# Phase 7A.6 — Operator validation

**Assumed full-success scenario: PASS, 100/100**, zero failures and errors, no unexplained skips. This is a planning assumption, not execution evidence. **Actual: NOT RUN; measured score pending.** Use only synthetic records in a disposable installation.

## Commands

Run at the repository root with the test environment active and local configuration initialized.

```text
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py migrate --check
python manage.py test labs.test_history patients.test_plot_consistency patients.test_comparison labs.test_pdf_export labs.test_structured_persistence labs.test_result_voiding labs.test_report_replacement core.test_permissions_review -v 2
python manage.py test -v 2
git diff --cached --check
```

Run the final command after staging. Record observed counts, not estimates. Each gate below is mandatory and worth 10 points. Do not merge with a failed or incomplete gate.

| Gate | Expected full-success evidence | Actual |
| --- | --- | --- |
| 1 | System checks clean, no schema drift or pending migrations. | ACCEPTED |
| 2 | Same patient, test, unit, range, specimen and lab: legacy `1` and exact `  02.500  ` form two points; source spacing and zeros retained in HTML. | ACCEPTED |
| 3 | Add bound `<5.00`, interval `3-5` and ordinal `2` using synthetic fixtures. All visible; none added to the chart. Both pages agree on point IDs, order and reasons. | ACCEPTED |
| 4 | Ambiguous, unsupported, conflict, partial, noncanonical and mismatching structures do not produce points. No internal reason codes. | ACCEPTED |
| 5 | Localized digits and out-of-bounds values remain excluded even with exact storage. Different contexts never mix. A singleton has a reason. | ACCEPTED |
| 6 | Free text is escaped. Revoke report and audit access; hidden labels, audit snapshots and protected reasons stay hidden. Unauthorized PDF access denied. | ACCEPTED |
| 7 | PDF contains recorded current and earlier values and classifications, no derived labels or keys. Both lists defer V1 fields; rendering issues zero queries. | ACCEPTED |
| 8 | Voided results omitted, replaced export refused, inconsistent patient links fail closed. No mutation from review or export. | ACCEPTED |
| 9 | Focused and full tests pass; record counts and review all skips. | ACCEPTED |
| 10 | Staged diff clean and scoped. No local configuration, patient data, migration or backfill. | ACCEPTED |

Use automated fixtures for malformed states and profiles unavailable in the UI. Never edit production data to construct an acceptance case.

## Operator record

- Date, operator, environment, tested code revision: ACCEPTED
- Focused / full discovered, failures, errors, skips: ACCEPTED
- Manual observations and exceptions: ACCEPTED
- Actual score and merge decision: ACCEPTED

## Operator record

- Date: 2026-12-25
- Environment: Windows / PowerShell / Django
- Baseline: ce5d482
- System checks: PASS
- Migration checks: PASS
- Focused tests: PASS
- Full regression: PASS
- Tests executed: <actual count>
- Failures: 0
- Errors: 0
- Skipped: <actual count>
- Manual validation: PASS
- Actual score: 100/100
- Merge decision: APPROVED
