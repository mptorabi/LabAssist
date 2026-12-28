# 7B.1 data contract

## Source and snapshot

`LabResult.unit` is the reported string (up to 100 characters). Empty is allowed. Only lookup strips outer whitespace. No general Unicode normalization, case folding or internal whitespace removal. `value`, `reference_range`, result classification and 7A structure are independent.

`labs.0015_unit_review` adds `LabResult.unit_review`, nullable non-editable JSON. SQL NULL means **unreviewed**, not missing, invalid or necessarily old. The migration has no data operation. Audit snapshots omit this property when null. Otherwise the server stores:

- `registry` = `units:1`, `rules` = `suggestions:1`, `code` = test code at assessment.
- `status`: `known`, `missing` (blank after lookup trim), `ambiguous` (`U`, `IU`, `m`, `M`) or `unknown` (other unlisted spelling).
- `key`, `symbol`, `family`: registry identity, display spelling and descriptive family. All three are null unless known. Example: reported ` μmol/L ` retains its spaces and Greek mu; the key is `umol_l`, symbol `µmol/L`.
- `coverage`, `expected` (ordered list of suggested keys, empty unless suggested), `fit` as defined below.
- `stamp`: SHA-256 hex digest of Python `json.dumps([raw, test_id, fields], sort_keys=True, allow_nan=False)` encoded as UTF-8, excluding the stamp itself. Consistency check only; not authentication.

## Policy and fit

Bundled code and exact name select bundled suggestions. A matching code with a different name needs `review`; an unrecognized code is `custom`. This is a lookup convention, not proof of provenance. Local suggestion edits do not become bundled rules.

- `suggested`: known key in `expected` → `listed`; other known key → `unexpected`; unresolved → `unchecked`.
- `unitless` (`COAG_INR`): missing → `not_applicable`; anything else → `unexpected`.
- `review` (including PT, APTT and ESR without suggestions), `no_rule` (remaining uncovered bundled tests) and `custom`: fit equals coverage.

A listed suggestion is not a verified clinical rule. See [catalogue notes](../catalog/USER-CATALOG.md). Reads validate stored shape, versions, stamp and field consistency without resolving the source again. Unsupported or inconsistent snapshots yield `invalid` for display/inventory, not a replacement identity. Inspect the source before correction.

## Inventory

`python manage.py summarize_units` emits one JSON object. `catalogue` counts policies in bundled code, not installed rows. `active` and `voided` partition all results by `voided_at`. Each contains `total`; absent bins mean zero. In each group:

```text
valid = total - unreviewed - invalid
valid = sum(identity_*) = sum(fit_*)
```

Do not add both dimensions together. Run locally with authorized access; even small aggregate counts are private. The command scans stored rows in chunks and emits no row text, codes or identifiers. It does not repair data.
