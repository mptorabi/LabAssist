# Phase 7A.1 — Structured result architecture and data contract

Priority: P0. Design review only. Baseline: `master` at `507a1753f1464ad373a6f0dc11270e1cd890bfd7` (6C.7).

The operator must be able to transcribe a result without deciding how software should interpret it. A future parser may describe its form, not its clinical significance. For example, `<0.01` states a bound, not an observation at `0.01`.

## Review package

- [Current paths and design decisions](7a1-design-decisions.md)
- [Proposed storage and parser contract](7a1-data-contract.md)
- [Synthetic acceptance cases](7a1-acceptance-cases.md) — specifications, not executed tests
- [Changelog](7a1-changelog.md)

## Requirements and review criteria

| ID | Required property | Review evidence |
| --- | --- | --- |
| SR1 | Separate raw transcription, user classification and catalogue guidance. | Decisions 1–2; A01–A05, A11–A13 |
| SR2 | Specify exact, bounded, qualitative, ordinal, interval, free-text and unavailable outcomes. | Contract payload table; A01–A14 |
| SR3 | Define deterministic parsing, context, versioning and safe refusal to guess. | Contract procedure; A04–A24 |
| SR4 | Preserve legacy rows and snapshots without a data migration or read-time reinterpretation. | Decisions 2–3; B01–B03 |
| SR5 | Prevent stale payloads, partial saves and unaudited reinterpretation. | Decision 4; B04–B08 |
| SR6 | Keep active selection, report ownership, chart safety, PDF and audit permissions intact. | Decision 5; B09–B12 |
| SR7 | Identify where components, units and specimen context belong without inventing them. | Decision 6; A20 |

Accept 7A.1 only after the operator reviews these decisions against the baseline, resolves blocking ambiguities and confirms a documentation-only diff. Acceptance does not mean the application implements these cases. No model, migration, parser, form, test, dependency, catalogue, permission or runtime configuration changes belong in this phase.

## Proposed delivery sequence

| Phase | Deliverable | Gate before proceeding |
| --- | --- | --- |
| 7A.2 | Nullable storage, constraints and validation | Prove exact SQLite round trips, legacy migration and snapshot compatibility. Do not populate production structures yet. |
| 7A.3 | Pure, versioned parser and synthetic tests | Demonstrate deterministic outcomes and rejection of invalid payloads. |
| 7A.4 | Standalone and grouped entry previews | Keep persisted derivation disabled until all writers in 7A.5 are safe. |
| 7A.5 | Transactional creation, correction, replacement, voiding and audit | Exercise rollback, replay and stale reviews before enabling writes together. |
| 7A.6 | History, Comparison, charts and PDF | Verify mixed legacy/structured histories and identical chart decisions. |
| 7A.7 | Legacy review and component design | No bulk conversion by default; require separate approval for reprocessing. |
| 7A.8 | Consolidation and operator validation | Record actual regression, migration and manual results. |

Unit equivalence and reference-range logic belong to 7B; specimen and time modelling to 7C; longitudinal patient context to 7D. Diagnosis, automated clinical interpretation and OCR are not parser features.
