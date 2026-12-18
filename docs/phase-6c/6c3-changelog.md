# Phase 6C.3 — Duplicate submission protection

- Protect web creation of standalone results and multi-result reports with signed, one-use form identifiers.
- Add a review warning for possible duplicates and an explicit way to save a verified separate report.
- Add migration `labs.0011_submissionreceipt` and synthetic regression coverage. No changes to existing clinical or audit rows.

Apply the files at repository root on a feature branch based on Phase 6C.2. Migrate before using the new views. Reopen forms loaded before deployment; check patient history before re-entering any uncertain submission.
