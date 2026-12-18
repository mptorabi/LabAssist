# Phase 6C.4 — Data contract

## State and authority

`LabResult.voided_at` is an application-managed nullable timestamp (UTC). NULL means active, not independently verified. Existing rows remain active; no historical actor, reason or date is inferred. An accepted operation sets this timestamp and `updated_at`, increments `revision` once and creates a `RecordAudit` with action `void`, record type `labs.labresult`, the same result ID and new revision. Actor FK, username snapshot, event time and trimmed reason (1–1000 characters) are stored in that event, not duplicated on the result. Before/after snapshots follow the existing exclusions. Old JSON snapshots remain untouched and may lack `voided_at`.

`objects` and reverse managers retain all rows. Use `.active()` for current data and `.voided()` for the archive. Voiding does not change the report revision, report status, sibling results or original creator. Application writes use `labs.voiding.void_result`; direct SQL, arbitrary ORM operations and external tools are outside these guarantees.

## Web contract

- `labs:result_void` takes `patient_pk` and `result_pk`. Requires `patients.view_patient`, `labs.view_labresult` and `labs.void_labresult`; change or delete rights do not substitute for the last permission. No automatic grant to existing ordinary accounts.
- GET shows a confirmation page. POST uses CSRF and a signed `proof` scoped to user, patient, result and revision for 30 minutes, plus `reason` and `confirm=on`. A successful POST redirects to the result. Invalid forms do not write; conflicts return 409, insufficient permissions 403, patient mismatch 404, unsupported methods 405, and handled database availability failures 503. Check history before retrying an uncertain request.
- `labs:voided_results` takes `patient_pk`, requires the two read permissions and paginates newest voids first. History shows the actor and reason under the existing result history read policy. Do not include unnecessary sensitive details in reasons.
