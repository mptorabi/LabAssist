# Phase 7A.3 — Changelog

Base: `39108b7` (Phase 7A.2). [Requirements](7a3-requirements.md) · [API](7a3-data-contract.md) · [Decisions](7a3-design-decisions.md)

## Added

- `labs/structured_parser.py`: offline V1 derivation, immutable test-specific rules, validated outcomes and snapshot verification.
- `labs/test_structured_parser.py`: synthetic A01–A24 coverage plus classification, precision, invalid configuration, tampering and database isolation checks.
- Phase documentation under `docs/phase-7a/`. The validation record is distributed separately for independent review.

## Updated

- README and product requirements link the parser phase and state the integration boundary.

## Deployment and rollback

Use the existing project and test dependencies. No new settings, migration, catalogue entry, command or background task. No change to data entry, corrections, history, export, plotting or audit. Results are not parsed on read or write. No operational data conversion or reverse migration is needed. Roll back by reverting the phase changes; do not reverse 7A.2 storage.
