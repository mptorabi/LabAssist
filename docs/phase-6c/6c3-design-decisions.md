# Phase 6C.3 — Design decisions

Insert a receipt under a database uniqueness constraint before writing the clinical data. A savepoint isolates the duplicate-key error; receipt, records and creation audits share the outer transaction. A browser button state alone cannot prevent a replay.

Similarity is advisory, not clinical identity. For a single patient, match either a nonblank report number or a nonblank laboratory name paired with the issue date. Collapse whitespace and case-fold the text. Only if neither key is available on the proposed report, compare all result tuples (test ID, effective test date, value, unit), ignoring order but retaining multiplicity. This fallback excludes notes, reference ranges and result kind. Separate single-result forms do not trigger report matching.

Users lacking report read permission always see the same generic verification prompt. Rechecking at save reduces stale decisions but does not promise global uniqueness across independent forms. Receipts accumulate per successful creation; deleting them can re-enable replay of still-valid tokens.
