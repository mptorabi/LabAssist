# 7A.7 — Decisions and deferred design

## Legacy review

No backfill on deployment, reads, exports, catalogue edits or parser upgrades. Inventory observes persisted structure only. Missing classification does not authorize inferring one. Ambiguous, unsupported, conflicting and invalid states stay available for review, never replaced by guessed numbers or zero. Resolve source errors only from authoritative evidence via existing authorized correction with reason and revision checks. Do not edit a source merely to force reprocessing.

## Inventory boundary

`labs/result_structure_inventory.py` owns projection, V1 validation and counting. The management command only handles CLI arguments and JSON serialization. Both modes stream the same single query with default ordering cleared, in chunks of 1,000 rows. The optional breakdown uses a fixed set of validated reason codes, not arbitrary database strings. Leave it off by default to limit disclosure of small groups. A read failure aborts the report before serialization.

## Controlled reprocessing (future proposal, not executable here)

Require separately approved scope, permissions, tested backup and restore, pinned parser/schema/profile and a dry run on a protected snapshot. Start with explicitly selected active unprocessed rows only. Exclude retired and superseded sources, missing classification, ambiguous candidates, conflicting, unsupported or invalid data and existing interpretations. Refer exceptions for human review without writes.

Compare proposed interpretation, classification consistency and downstream chart eligibility before approval. Require explicit review of semantic changes. At apply time lock and recheck ownership, lifecycle, source, revision and prior storage. Skip stale rows. Commit approved derived fields, revision and audit atomically in bounded batches. Retain actor, approval, reason, versions, before/after snapshots and a unique run/row key for idempotency. Never rewrite source or old events. Stop on unexpected differences. Reconcile counts and outputs. Roll back through audited compensating changes only when the applied revision still matches; escalate intervening edits. Restrict detailed records and keep public reports aggregate-only.

## Multi-component design (deferred)

Today `A:1; A:2` is one parent, not a dictionary or two measurements. Delimiters, repeated labels and `1/2` do not establish a schema. Never split on punctuation alone. A report with multiple independently recorded results remains a different case.

A future version may attach an immutable ordered component set to a specific parent revision and approved versioned profile. Use a stable set ID and unique (set ID, ordinal), not a label key. Preserve raw label, raw value, optional source span, explicit unit, optional mapped code, classification, interpretation status and provenance separately. In the example ordinals 1 and 2 both retain label A. Missing is not zero. Do not infer units, ranges or identity from position alone.

Inherit access, patient, report and lifecycle from the parent. Reject ambiguous boundaries and partial publication. Publish a complete set atomically with audit; correction supersedes the set, void hides it, replacement requires fresh derivation. Retain older sets for authorized historical review. No component may independently count as a parent, feed a chart or appear in exports without separately approved matching, unit and presentation rules. No component tables or APIs ship in 7A.7.
