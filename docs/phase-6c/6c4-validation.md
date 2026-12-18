# Phase 6C.4 — Result Voiding Validation

**Status:** Passed locally, as reported by the operator through manual browser acceptance. No blocking issues were reported.

## Validation results

| Check | Operator-reported result |
| --- | --- |
| Django system check | Passed |
| Model and migration consistency | Passed |
| Migration plan, application and verification | Passed |
| Availability of `labs.void_labresult` | Passed |
| Focused regression suite (`labs.test_result_voiding`) | Passed |
| Full Django test suite | Passed |
| Manual browser acceptance | Passed |

The operator reported overall success. Exact test totals, Python and Django versions, and individual command outputs were not supplied. The focused tests are included in the full suite.

## Database changes

The following migrations are new relative to Phase 6C.3:

- `core.0002_recordaudit_void` adds the void audit action.
- `labs.0012_result_voiding` adds the nullable void timestamp and the `labs.void_labresult` permission.

Existing results remain active. The new permission must be granted explicitly to designated reviewers.

## Manual acceptance criteria

- **Permissions:** Users without the void permission cannot void a result, even if they can correct it.
- **Confirmation:** Cancellation, a blank reason or missing confirmation leaves the result unchanged.
- **Audit history:** A successful void preserves the original data and prior history, adds one revision and records the actor, time and reason. The voided result cannot be corrected or voided again.
- **Stale and duplicate submissions:** A correction invalidates an earlier confirmation. Competing submissions must commit only one void event and one revision increment. Verify the stored history, not just the browser response.
- **Historical access:** The archive, result detail and original report identify voided results. Other results in the report remain unchanged. Standalone results can also be voided.
- **Active use:** Voided results are excluded from active history, charts, comparisons and new PDF exports, including previous observations. Check reports with no remaining active results. Previously exported PDFs remain unchanged.

## Reproducing the checks

Use an isolated checkout and synthetic records only. Follow `docs/local-setup.md` and install `requirements-test.txt`. Never copy a live database into a test checkout.
```powershell
python -m config.local_setup
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py migrate --plan
python manage.py migrate
python manage.py showmigrations core labs
python manage.py test labs.test_result_voiding -v 2
python manage.py test
