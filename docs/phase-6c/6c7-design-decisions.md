# Phase 6C.7 — Design decisions

## Inspect both sides of a replacement

The existing one-to-one relation and increasing-ID constraint prevent branching and backward edges, but do not compare patient IDs across rows. A successor can have an invalid predecessor even when its own forward link is empty. Use one model predicate for both directions. Join both neighbors for list and detail reads to avoid per-row lookups.

## Validate at use time

Django does not call `full_clean()` automatically on every save. Bulk updates and external writes can bypass model validation. Check the affected report before rendering links or accepting writes. Return a conflict instead of guessing ownership. No schema migration or silent repair is appropriate for ambiguous clinical records.

The replacement transaction refreshes the source after its conditional revision claim to discard cached relations. Compare the reviewed state using the pre-claim revision; the claim itself is not an intervening edit. The surrounding transaction owns the receipt, new rows, retirement and audit events.

## Evidence boundaries

Use synthetic data for both normal and intentionally inconsistent fixtures. Only the isolated Django tests construct an invalid edge. Do not reproduce it on a real installation. Automated tests inspect PDF text and HTTP responses; an operator still needs to check browser navigation, document readability and the effective permissions of separate accounts. Previously downloaded PDFs cannot be recalled.
