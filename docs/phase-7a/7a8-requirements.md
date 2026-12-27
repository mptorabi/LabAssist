# Phase 7A.8 — Consolidation and validation

The release gate is evidence that the existing workflows agree, not a new result format. Scope follows [SR1–SR7](7a1-requirements.md) and the [acceptance cases](7a1-acceptance-cases.md). Profile-dependent examples are not promises of base-rule support.

## Coverage map

Module names below are relative to `labs` unless qualified.

| Requirement | What must hold across workflows | Regression evidence |
| --- | --- | --- |
| SR1 | Preview and grouped review agree; both preserve the transcription on confirmation. | `test_entry_preview`, `test_structured_consolidation` |
| SR2–3 | Valid shapes, canonical numbers, versioned rules and explicit refusals remain distinct. | `test_structured_parser`, `test_structured_storage` |
| SR4 | Upgrade preserves source rows, report links, void state and audit snapshots. Reads must not backfill. | `test_structured_migration`, `test_legacy_review` |
| SR5 | No stale interpretation after correction, no second save on replay, no partial replacement. | `test_structured_persistence`, `test_submissions`, `test_report_replacement`, `core.test_audit` |
| SR6 | Permission revocation, active selection, chart consistency and PDF boundaries survive edits. | `core.test_permissions_review`, `patients.test_plot_consistency`, `test_pdf_export`, `test_structured_consolidation` |
| SR7 | Repeated labels stay in one observation; incomplete chart context cannot be inferred. | `test_legacy_review`, `test_structured_migration`, `test_history` |

## Exit criteria

Require clean Django and migration checks, focused regressions, a full suite, synthetic manual acceptance and an operator-confirmed [validation record](7a8-validation.md). Resolve failures, unexplained skips, data drift or disclosure before merge. A prefilled outcome or an expected count is not evidence. Component persistence, historical reinterpretation and new clinical rules remain out of scope.
