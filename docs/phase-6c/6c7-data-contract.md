# Phase 6C.7 — Report replacement integrity contract

For each immediate edge `source.replaced_by = successor`, both reports must have the same `patient_id`. Check both the predecessor and successor of the report being opened. This is separate from the ownership check on linked results.

## Inconsistent links

- The report list retains the local report number, laboratory and issue date. It shows an unavailable warning instead of navigation or the neighboring report ID.
- With the required permissions and the correct patient URL, report detail, PDF, report correction/history and replacement return HTTP 409. A replaced source can return the existing historical PDF refusal. These responses must not include the other report ID or a PDF.
- The normal authorization and patient lookup checks run first. This does not grant access to records under another patient URL.
- `LabReport.full_clean()` rejects a cross-patient replacement. Replacement checks the source again during the transaction. A conflict must leave no successor, receipt or retirement events from the failed request.

## Operator response

Stop using the affected reports and any previously exported copies. Do not try another patient URL or edit SQLite manually. Restrict access, preserve a protected backup following the [backup procedure](../backup-restore.md) and request authorized reconciliation against the original documents. Recheck both ends on an isolated copy before resuming use. Do not post patient identifiers, exports or database copies to the issue tracker.

There is no automatic data repair, database-wide scan, new permission or change to stored event formats. The guard does not recursively quarantine an entire chain or rewrite independently stored results.
