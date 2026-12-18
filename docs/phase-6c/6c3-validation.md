# Phase 6C.3 — Validation report

Use a disposable checkout, isolated test settings and a fresh disposable database. Verify the database target before running migration commands. Use synthetic patients only. Install requirements-test.txt and follow the local setup guide.

```sh
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py migrate --plan
python manage.py migrate
python manage.py test labs.test_submissions
python manage.py test
```

Manual checks:

- Submit the same valid form twice, including simultaneous requests. Verify one committed receipt and one set of creation audits. Check that a later replay returns 409. Repeat for standalone and multi-row entry.
- Correct an invalid draft, review and return to editing. Confirm that no receipt exists until save.
- Repeat a report number for one patient. Check the warning, edit the proposal, then explicitly confirm a separate report. Inspect both originals and audit records. Repeat with matching laboratory/date and with sparse headers.
- For an entry user without report read permission, compare the generic prompt with and without existing reports. Verify no history link or existence signal.
- Record environment, migration plan, test totals and any failures before merging. A focused run is included in the full suite, not additional coverage.

## Automated validation results

- Django system check: PASSED (0 issues).
- Migration consistency: PASSED (no changes detected).
- Migration plan: PASSED (labs.0011_submissionreceipt only).
- Migration application: PASSED.
- Focused submission tests: 11/11 PASSED (0.888s).
- Full regression suite: 481/481 PASSED (40.587s).
- Failures: 0.
- Errors: 0.

The focused tests are included in the full regression suite.
Manual browser and concurrent submission checks remain pending.
