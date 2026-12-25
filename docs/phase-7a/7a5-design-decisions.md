# Phase 7A.5 — Design decisions

## One audited writer

Entry, grouped rows and successors already call `core.audit.create_record`. Derivation and independent snapshot verification run inside the existing transaction. Explicit assignment of all fields avoids a stale operator or number after reclassification. The correction form clears incompatible derived data only on its temporary model instance. The service reloads after the conditional revision claim; it never trusts that instance as the persisted before image. Existing void and replacement services retire rows without touching the derived columns.

## Review versus direct entry

The UI posts `confirm` from preview/review and requires one matching proof. The keyed digest covers the token, cleaned header, ordered completed rows, test IDs, all derived fields and the permitted match set. The single-result path uses one row and no header. Human-readable preview labels are not signed or stored. Versioned entry signing invalidates forms from before this change. Reload those forms before entry.

A missing, duplicated or outdated proof for `confirm` returns to review without committing the receipt. Similarity warnings and replacements still require explicit confirmation and a valid proof, including on `save`. Existing direct `save` requests without a warning, replacement or proof remain supported; these are fresh submissions, not confirmations. Single entry may also omit the action as before. A proof is a consistency check, not authorization or evidence that a human reviewed the screen. Form permissions, CSRF, signed nonces, replacement source revisions and replay protection remain independent controls.

## Read boundary

`grouped_history` still requires eligible raw syntax, magnitudes, classification and context. For an attempted structure validate the stored shape and require exact Decimal equality with the raw candidate. Do not derive on reads. An all-null legacy row retains the previous decision. History and Comparison share this check. No new exposure of internal rules, audit material or archived values in PDFs.

## Deployment and recovery

Use [backup and restore](../backup-restore.md) before live writes. Deploy consistently across workers and reopen outstanding forms. Do not reverse migration 0014 to undo code: populated columns and immutable audit history must be preserved. If necessary stop writes, reconcile entries since the backup and coordinate a matched recovery. A source revert alone cannot undo committed records.
