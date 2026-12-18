# Phase 6C.5 — Report Replacement validation

**Status: Passed (operator-reported).**

The operator reported successful automated and manual validation of Phase 6C.5. No unresolved issues were reported.

## Automated test results

| Test suite | Result |
| --- | --- |
| Report replacement (`labs.test_report_replacement`) | 17/17 passed |
| Result voiding (`labs.test_result_voiding`) | Passed |
| Duplicate submission handling (`labs.test_submissions`) | Passed |
| Report entry (`labs.test_report_workflow`) | Passed |
| Full Django test suite | **515/515 passed** |

The full suite includes the 17 report replacement tests and the regression suites listed above.

## Database and permissions

The Phase 6C.5 migrations are `core.0003_recordaudit_replace` and `labs.0013_report_replacement`. Existing reports should have no successor immediately after upgrade. Replacement requires `labs.replace_labreport` and the other [required permissions](6c5-data-contract.md).

## Browser acceptance

The operator reported that the manual browser scenarios passed:

- Cancelling replacement left the original report and its results unchanged. A blank reason or missing confirmation prevented submission.
- Confirming replacement created a successor and voided only the active source results. Previously voided results retained their original reasons.
- The original report remained accessible as a read-only historical record. The audit history showed the actor, timestamp, reason and revision changes.
- Active history, charts and comparisons excluded retired results.
- PDF export worked for the current report and was blocked for the replaced report. Previously downloaded PDFs remained unchanged.
- Submitting from a second tab did not create another successor. Links worked in both directions across successive replacements.

## Reproduction

Use an isolated database and synthetic records. Follow [local setup](../local-setup.md) and [backup and restore](../backup-restore.md). Run the following commands from the project root in the project virtual environment:
```powershell
python --version
python -m django --version
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py migrate --plan
python manage.py migrate
python manage.py showmigrations core labs
python manage.py test labs.test_report_replacement -v 2
python manage.py test labs.test_result_voiding -v 2
python manage.py test labs.test_submissions -v 2
python manage.py test labs.test_report_workflow -v 2
python manage.py test
