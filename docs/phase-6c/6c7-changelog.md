# Phase 6C.7 — Consolidation and validation changelog

Base: `1ac69f5`. Operator validation outstanding at packaging time.

- Guard report navigation, detail, correction/history, PDF export and replacement when immediate replacement links cross patient boundaries.
- Reject inconsistent links during model validation and refresh the source before the final replacement state comparison.
- Add ten synthetic integration tests in `labs/test_consolidation.py` covering the [acceptance requirements](6c7-requirements.md), including positive same-patient navigation and negative cross-patient cases.
- Update the README and distinguish historical product milestones from current capabilities.

No dependency, migration, catalogue, URL or permission changes. No records are modified by installing these files. Review the [integrity contract](6c7-data-contract.md) for handling existing inconsistencies. Use the normal [safe update process](../local-setup.md); do not reinstall the catalogue as part of this update.
