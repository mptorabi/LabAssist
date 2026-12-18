# Phase 6C.5 — Report Replacement: requirements

Use replacement when a complete revised source document supersedes a report for the same patient. For a transcription error use correction; for an isolated invalid observation use result voiding. Never transfer records between patients.

1. Show the source identity, patient, original active observations and proposed new report before committing. Entry starts blank. Transcribe every result from the revised document; omitted results are not carried forward.
2. Require authenticated access, CSRF protection, all permissions in the data contract, a reviewed proposal, one nonblank reason and explicit permanent confirmation. Cancel, edit and review must not save.
3. Save a new report with at least one completed result. Retain the original header and all its results. Void every still-active original result, even if absent from the successor. Preserve previous voids and unrelated records.
4. Record changes and the submission receipt atomically. Reject stale sources, mixed ownership, repeated replacements and replay. Allow replacement of a current successor as a new step in the chain.
5. Display historical links and status. Keep archived history readable, disable source corrections and new PDF downloads, and exclude retired observations from active views. Do not alter files already exported.

Not included: partial merge, copying prior values, restoring a superseded record, reassignment, deletion, clinical interpretation or retroactive PDF revocation.
