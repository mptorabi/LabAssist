# Phase 7A.5 — Operator validation

**Actual status: NOT RUN / PENDING OPERATOR VALIDATION.** No automated or manual application results are claimed. The expected scenario is 100/100, not a measured score. Use a disposable test environment with synthetic data only.

## Commands

From the repository root, with the project test environment active:

```text
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py migrate --check
python manage.py test labs.test_structured_persistence labs.test_structured_storage labs.test_entry_preview labs.test_report_replacement labs.test_result_voiding labs.test_submissions labs.test_history patients.test_plot_consistency core.test_audit -v 2
python manage.py test -v 2
git diff --cached --check
```

Run the final command after staging the intended files. Record actual discovery counts and any skips separately; do not infer them from an earlier phase.

## Expected full-success scenario only

Each gate is worth 10 points. Every gate is required; any failure, unexplained skip or incomplete gate blocks acceptance.

| Gate | Expected evidence for 10/10 | Actual |
| --- | --- | --- |
| 1 | Checks clean; no model drift or pending migration | Pending |
| 2 | Preview and edit write nothing. Save numeric `  ≤۱۲.۵۰  `; source unchanged, `bound`, `le`, `12.5`. Replay adds nothing. | Pending |
| 3 | Grouped numeric `12.50` and `>8` derive independently. Blank rows omitted. Supplied storage fields ignored. | Pending |
| 4 | Changed input, rule version, duplicate or missing confirmation proof returns to review. A fresh confirmation succeeds once. | Pending |
| 5 | Correct bound to exact, then change classification to text. Old operator and number clear as applicable. Before/after and attribution match. | Pending |
| 6 | No-op and stale revisions rejected. Metadata-only legacy edit retains nulls. Source correction derives once per committed revision. | Pending |
| 7 | Void retains the outcome. Replacement derives its own result. A stale source or changed proposal cannot retire the original. | Pending |
| 8 | Parser, verification and audit failures roll back receipt, header, rows, revision and events. Retry after rollback succeeds. | Pending |
| 9 | Compare History and Comparison using matching context. Legacy and matching exact values remain eligible; mismatched, incomplete and non-exact outcomes are excluded. PDF and permission regressions pass. | Pending |
| 10 | Focused and full suites pass, zero failures/errors, skips reviewed. Staged diff clean and limited to intended files. | Pending |

## Operator record — complete after execution

- Date, operator, branch, tested revision or staged tree: pending
- OS, Python, Django, database and test environment: pending
- Checks and migration status: pending
- Focused suite — run / failures / errors / skips: pending
- Full suite — run / failures / errors / skips: pending
- Manual evidence, anomalies and resolutions (no patient data): pending
- Actual score: unscored / 100
- Decision and reviewer: pending; do not merge until accepted
