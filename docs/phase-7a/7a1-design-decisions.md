# Phase 7A.1 — Design decisions

Baseline observations describe 6C.7. Decisions below guide future implementation; they do not change current behavior. See the [field contract](7a1-data-contract.md).

## 1. Do not overload existing classifications

[LabResult and LabTest](../../labs/models.py) already separate a required `value` (255 characters), explicit `result_kind` (blank, numeric, qualitative or text) and catalogue `input_type` (text, numeric, qualitative or structured). The last is a hint, not a rule. Aliases, panels and test units are selection aids, not evidence of what an observation means.

Keep all three. Never map a catalogue default into an explicit classification or turn a numeric-looking qualitative code into a number. Store structure separately from `unit`, `reference_range` and `notes`. Support standalone results and same-patient report links without a second owner.

## 2. One optional structure on the result row

Prefer nullable columns on `LabResult` for V1. This keeps ownership, revision, active filtering and before/after capture on one record. A separate one-to-one model would require explicit snapshot joins and orphan handling. A JSON payload alone makes mutually exclusive shapes harder to constrain. The trade-off is sparse columns and more explicit validation.

Use Python `Decimal` from strings. For SQLite propose canonical decimal text columns to avoid rounding through numeric affinity. Do not sort or compare these columns lexically or cast to REAL. Require exact round-trip tests before accepting storage. Raw spelling and precision remain in `value`.

## 3. Preserve the legacy boundary

Add nullable fields without semantic defaults. No backfill, catalogue lookup, revision increment or audit rewrite during migration. SQLite may rebuild a table; compare values, identifiers, links, timestamps, revisions, void markers, receipts and audit JSON before and after on synthetic fixtures. Include standalone, replaced and unclassified results. Do not reprocess on read, export, startup or catalogue update.

[Audit snapshots](../../core/audit.py) enumerate concrete fields automatically. Adding columns can change new snapshots even without parser code. Omit the entire derived group for an all-null row to preserve the old snapshot shape; otherwise include every derived field, including nulls, as stable JSON scalars. Readers must tolerate missing keys. Never edit historical events. Before a future upgrade use the [backup procedure](../backup-restore.md); reversing a migration dropping populated columns is not lossless. Stop writes and arrange authorized matched code/database recovery with reconciliation of later entries if needed.

## 4. One transactional write policy

| Current path | Future responsibility |
| --- | --- |
| [Single form](../../labs/forms.py), [single entry](../../labs/views.py), [row forms](../../labs/report_forms.py), [report entry](../../labs/report_views.py) | Preserve unstripped raw text and existing blank-row handling. Use the same server-side derivation for preview and commit. Ignore client-supplied derived fields. |
| [Submission review](../../labs/submissions.py) | Preserve exact raw matching; do not equate `1.0` and `1`. Bind reviewed structure and parser/rule versions to confirmation. If they change, request new review without consuming the receipt. |
| [Correction form](../../core/corrections.py) and [audit service](../../core/audit.py) | Keep derived fields out of `EDITABLE`. Derive inside the transaction, before `full_clean()` and after capturing the original snapshot for corrections. Include all changed and cleared columns in `update_fields`. |
| [Voiding](../../labs/voiding.py) and [replacement](../../labs/replacement.py) | Retain structure on retired rows. Derive successors from their own reviewed inputs. Preserve stale-source checks, existing void events and ownership guards. |

If `value` or `result_kind` changes, discard the entire old structure and derive anew. Test identity remains immutable. V1 rules do not use notes, dates, unit, range or report metadata; edits only to those fields preserve structure and provenance, including absence. A no-op must not upgrade a parser. A dependency change requires a new contract. No signal, admin shortcut or bulk update may bypass this policy.

Keep the conditional revision claim as the first database operation in correction. A stale revision, invalid structure, unexpected parser failure or failed audit must roll back the operation, including receipts where applicable. Ambiguity is a valid raw-only outcome. Preserve attribution, correction reasons and [6C.6 access boundaries](../phase-6c/6c6-data-contract.md).

## 5. No new chart or disclosure path

[History](../../labs/history.py) parses a limited decimal grammar for plotting. [Comparison](../../patients/comparison.py) shares `grouped_history`. Keep the [6C.1 eligibility rules](../phase-6c/6c1-data-contract.md), including exact labels, complete context, explicit numeric classification, magnitude limits and raw syntax. For legacy rows retain the existing decision. For attempted structures also require a valid exact decimal equal to the existing raw numeric candidate. Never plot corrupt or incomplete structures, thresholds, interval midpoints or ordinal ranks as measurements. Install this exclusion guard before enabling structured writes, even if presentation waits for 7A.6.

[PDF selection](../../labs/pdf_views.py) and [rendering](../../labs/pdf_export.py) retain active-only ownership checks, historical limits, original text and classification. No read-time derivation or exposure of protected reasons, snapshots or rule internals. Preserve [6C.7 link handling](../phase-6c/6c7-data-contract.md). A blocked report must not become exportable through a structured view.

## 6. Components are not ranges or panels

Keep composite source text intact. A future component belongs to one parent result, with a stable component key, source order, raw component text, optional unit and its own typed payload. The parent governs revision, permissions, audit and retirement. A panel selects multiple tests; it does not define components of one observation. Defer repeated keys and lifecycle tests to 7A.7. Do not split on punctuation or create child rows in V1.
