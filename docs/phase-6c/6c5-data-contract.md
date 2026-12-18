# Phase 6C.5 — Data contract

## Storage

`LabReport.replaced_by_id` is a nullable, unique self-reference with PROTECT on the successor. NULL means current, not necessarily that any result is active. `report.replaces` resolves the immediate predecessor when present. The database requires a larger successor primary key to prevent cycles; the application enforces same-patient ownership. Existing rows start with NULL. No backfill of historical audit JSON is required.

The original header gains one revision and a `replace` audit event with actor, timestamp, trimmed reason and before/after snapshots including `replaced_by_id`. Every previously active source row gains one revision, `voided_at` and a `void` event with the same reason. Previously voided rows remain untouched. New records receive standard `create` audits. A successful submission creates one receipt. Direct SQL and bulk model updates do not implement this contract.

## Web contract

`labs:report_replace(patient_pk, report_pk)` requires all of:

- `patients.view_patient`
- `labs.view_labreport`, `labs.view_labresult`
- `labs.add_labreport`, `labs.add_labresult`
- `labs.void_labresult`, `labs.replace_labreport`

GET issues a scoped entry token. POST reuses report entry fields and actions. Final `action=save` requires a valid `submission_token`, matching `review_proof`, a single `reason` (1–1000 trimmed characters), and one `confirm_replace=yes`. Existing row and date validation applies (up to 100 rows).

Success redirects to the successor. Invalid proposals return the form for review. Missing permissions return 403 for signed-in users; unknown patient/report pairs return 404. Conflicts on save return 409. On a database availability error or lost response, inspect history before retrying.
