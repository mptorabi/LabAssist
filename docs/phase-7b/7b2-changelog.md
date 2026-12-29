# 7B.2 — Changelog

Relative to 7B.1:

- Added a versioned, directional conversion registry and read-only Decimal preview service. Initial coverage: Hemoglobin `g/dL ↔ g/L` only.
- Added destination selection, separate derived output, rounding disclosure, calculation details and reset on individual result pages. Existing access and cache controls remain in force.
- Added synthetic service, registry and view tests in `labs/test_unit_conversion.py`. Updated the README and phase documents.
- No schema, dependency, catalogue installation, patient data, history, chart, comparison, audit or PDF changes. No background processing.

A fully migrated 7B.1 installation needs no new migration. To remove the feature, restore the prior application files and remove the 7B.2 additions; no conversion data exists to undo. Follow the [project update procedure](../../README.md#upgrade-from-7b1).
