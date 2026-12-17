# 6C.1 · Release notes

**Unified comparability rules** · Update from `2d7c2c71ba03dac8f6e52db9e8294253d4e8a5e3`.

- [Requirements and scope](6c1-requirements.md)
- [Design decisions and limitations](6c1-design-decisions.md)
- [Data contract and examples](6c1-data-contract.md)
- [Validation record and reproduction](6c1-validation.md)

## What users will notice

History and Comparison now require the same recorded context and explicit numeric
classification. Some older charts will split or disappear. This does not delete
observations. Look in **Plot eligibility** for a chart link or the first reason
a result is not shown on a chart. Do not reclassify results just to obtain a
plot. Check the original report before considering an authorized correction.

Report labels are hidden from readers without report access. Tables and SVGs
scroll within their own regions on narrow screens. Each chart has its own scale.
Raw data review is not clinical interpretation.

## Implementation and tests

- `labs/history.py`: shared grouping, exclusion reasons, chart indexing, exact
  magnitude checks and high-precision scaling.
- `patients/views.py`, `patients/comparison.py`: scoped queries, joined report
  loading and permission-aware display.
- `patients/templates/patients/`: both review pages and the shared
  `_comparison_observations.html`, `_plot_rules.html`, `_plot_labels.html`.
- `core/static/core/css/styles.css`: styles scoped to review components.
- `patients/test_plot_consistency.py`: new cross-view acceptance coverage.
  `labs/test_history.py`, `patients/test_comparison.py` and `patients/tests.py`:
  explicit numeric fixtures, singleton behavior, classification precedence and
  decimal precision regression cases. The old empty-chart placeholder is gone.
- `README.md` and `docs/phase-6c/`: navigation, current capability notes and
  the release record. Earlier validation reports remain historical.

## Upgrade and rollback

This is a source update, not a new installation. Stop the server, verify a
private backup, start from the clean baseline on a separate branch, review the
patch and run the checks in the validation record. No files are deleted or
renamed, no migrations or dependency changes are required, and no catalogue
installation, key rotation or data conversion is part of the update.

If checks fail, stop before merging. Reverse the unchanged staged patch or
switch back to the clean baseline branch after committing the feature. After
merge, use a reviewed revert of the release through a pull request. Do not
restore an old patient database for a code-only rollback. Returning to 6B also
restores its inconsistent plots and less restrictive report label display.
