# Phase 7A.3 — Design decisions

1. **Keep transcription authoritative.** Normalize a working copy only: strip outer whitespace, translate Persian and Arabic-Indic digits and expand ≤/≥. Match the entire token. Do not infer a test from its label or infer meaning from a numeric prefix.
2. **Separate configuration errors from uncertainty.** Reject invalid inputs and rules before deriving. Explicit text and blank classification take precedence over declared composites. Filter candidates by profile before classification; do not use declaration order to break ties. For example, `1` may be a category rather than a number. A bound never becomes an exact observation.
3. **Preserve decimal precision.** Construct Decimal from matched text, remove redundant zeroes using string operations and enforce 38 integer and 38 fractional digits after canonicalization. No float conversion or rounding. Check range order numerically after precision checks; keep equal endpoints as a range.
4. **Reuse storage safeguards without activating writes.** Validate every derived state with the 7A.2 validator. Return a detached snapshot and provide explicit re-derivation for checking it. The SQLite test writes only synthetic rows in a disposable test database. Application code does not call the parser.
5. **Defer operational trust.** Frozen profiles prevent ordinary mutation, not impersonation. Future integration must control profile selection, immutable archives, revision checks and audit. Do not load a client-selected rule set or treat a matching snapshot as approval to save.

[Contract](7a3-data-contract.md) · [Acceptance examples](7a1-acceptance-cases.md)
