# Testing LabAssist

Use a disposable Windows checkout with [local setup](../local-setup.md) complete and the synthetic database migrated. Run from the repository root in PowerShell. Inspect `manage.py migrate --plan` before applying any migration.

Initialize a private local key first. Django tests use a separate test database. Use only synthetic fixtures and never supply patient databases to test tools.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-test.txt
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe manage.py migrate --check
.\.venv\Scripts\python.exe manage.py test patients.tests.PatientLabHistoryViewTests.test_history_displays_placeholder_for_empty_notes -v 2
.\.venv\Scripts\python.exe manage.py test labs.test_legacy_review labs.test_report_replacement patients.tests.PatientLabHistoryViewTests labs.test_history -v 2
.\.venv\Scripts\python.exe manage.py test labs.test_trends -v 2
.\.venv\Scripts\python.exe manage.py test labs.test_references labs.test_reference_migration -v 2
.\.venv\Scripts\python.exe manage.py test labs.test_unit_conversion -v 2
.\.venv\Scripts\python.exe manage.py test labs.test_units labs.test_unit_migration -v 2
.\.venv\Scripts\python.exe manage.py test labs.test_structured_consolidation -v 2
.\.venv\Scripts\python.exe manage.py test labs.test_structured_migration -v 2
.\.venv\Scripts\python.exe manage.py test labs.test_consolidation -v 2
.\.venv\Scripts\python.exe manage.py test
```

These commands are instructions, not evidence of a passing run. Keep the [7B.4 record](../phase-7b/7b4-validation.md) historical. Record new evidence in the candidate’s own [validation document](../templates/validation.md). Resolve failures and verify manual acceptance before merging. Do not include real inventory output.

## Manual checks

Use separate users with and without access. Compare detail, History, Comparison and both PDF modes for the same synthetic observations. Include missing context, exclusions, corrections, voids and replacements. Verify denied requests and check that private labels do not appear in exports or counts. Record the browser, dataset size, timing method and observed outcomes separately from Django results.

For documentation-only work, review `git diff --cached --name-status`, run `git diff --cached --check`, resolve relative links and heading fragments, inspect template metadata and preview changed pages. Mark omitted checks explicitly under the [validation policy](validation-policy.md).
