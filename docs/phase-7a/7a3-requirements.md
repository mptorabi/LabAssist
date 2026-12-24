# Phase 7A.3 — Structured result parser V1

Baseline: `39108b7` (7A.2). [Contract](7a3-data-contract.md) · [Decisions](7a3-design-decisions.md) · [Changelog](7a3-changelog.md)

## Acceptance gates

- Implement the [ordered V1 procedure](7a1-data-contract.md) as a deterministic offline function. Do not consult the catalogue, clock, patient, locale, network or database.
- Preserve accepted raw text, explicit classification and test identity. Emit exactly ten storage fields with V1 provenance. Refusals are complete attempts without a payload; invalid input or configuration raises an error.
- Cover [A01–A24](7a1-acceptance-cases.md), profile collisions, precision boundaries, classification precedence, snapshot tampering and immutable configuration. Prove the maximum decimal survives a synthetic SQLite round trip and plain creation remains unprocessed.
- Require a clean system check, no migration drift, no unapplied baseline migrations and successful focused and full suites before acceptance. See `labs/test_structured_parser.py` for the executable cases. Test results are recorded separately.

## Integration boundary

No production rule registry, preview, automated derivation, migration, historical conversion, clinical classification or rendering change. Existing safeguards on creation and correction remain in force. 7A.4 may present previews; production writes remain gated on the coordinated 7A.5 lifecycle work. A preview must not be treated as permission to persist an outcome.
