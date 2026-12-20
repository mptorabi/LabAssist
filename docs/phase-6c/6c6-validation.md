# Phase 6C.6 — Permissions & Audit Review validation

**Status: Pending operator validation.** No execution results are claimed in this package. The operator reported 515 passing tests on 6C.5; that is a baseline, not a result for this phase.

Base: `fd1af59`. Record the candidate commit or archive identifier, date, OS, Python, Django, database backend and operator below. Use synthetic data and an isolated local environment.

## Automated checks

```console
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py migrate --check
python manage.py test core.test_permissions_review -v 2
python manage.py test core.test_audit labs.test_result_voiding labs.test_report_replacement labs.test_report_workflow labs.test_pdf_export patients.test_plot_consistency -v 2
python manage.py test
```

| Item | Observed result |
| --- | --- |
| Environment, date, operator and candidate | Pending |
| System, schema drift and pending migration checks | Pending |
| Dedicated permission tests (16 defined) | Pending |
| Targeted regressions | Pending |
| Full suite, including new tests | Pending |

Record actual totals, failures, errors and skips separately. Do not sum overlapping test runs.

## Browser acceptance

Use non-superusers and the [grant matrix](6c6-data-contract.md). Prepare a synthetic patient, report, linked and standalone results, and an audited correction with a distinct old value and reason. Use separate browser sessions.

| Scenario and expected outcome | Observed result |
| --- | --- |
| H without A: status and revision visible; creator, previous values and stored reasons absent from HTML, including `?page=1` | Pending |
| A alone: direct correction URLs denied. R + A: standalone events visible, linked events restricted. H + A: both visible, no save control | Pending |
| Editor with P + change_patient but no A: valid correction succeeds, reviewer sees actor and reason, editor cannot read events | Pending |
| Revoke A including group grants; reload in a new request and confirm restricted history and `Cache-Control: no-store` | Pending |
| Staff without A: clinical admin denied. Staff with H + A: read-only, no add/edit/delete | Pending |
| Authorized reader: wrong patient URL returns 404. Anonymous access redirects to login | Pending |
| Synthetic void and replacement: existing operation grants still required; warnings remain visible without A and reasons are restricted | Pending |

Document exceptions, resolution, retest results and final decision. Do not include clinical data, session tokens or credentials. Mark passed only after the operator confirms the checks and acceptance scenarios.
