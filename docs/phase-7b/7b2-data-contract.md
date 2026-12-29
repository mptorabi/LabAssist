# 7B.2 — Conversion data contract

## Request and visibility

The existing `labs:result_report` view enforces login, `RESULT_READ`, patient/result pairing and `never_cache`. The only conversion input is a repeated-key-aware GET parameter named `target`. Do not submit report text or factors in the URL.

- No target: list eligible destinations without calculating.
- Exactly one matching unit key (`g_l` or `g_dl`, depending on direction): verify snapshots and compute from the stored number.
- Blank, repeated, same-unit or unrelated target: no product. Extra fields cannot override the source, factor, test, direction or rule.
- Removing the query returns the original view. A URL identifies a request against the current revision, not a permanent calculation.

## Service

`conversion_preview(result, targets=())` expects an already authorized result and a sequence of keys. `None` suppresses the section for voided rows, superseded reports and inconsistent patient links. Otherwise a frozen `Preview` carries:

- `reason`: explanatory text when unavailable; `choices`: direct rules for this test and source, if selectable.
- `rule` and `calculated`: absent (`None`) unless successful. The product is a Decimal. `exact_text` uses fixed-point notation.
- `display`: presentation text only; `rounded` records a numerical difference. `version` identifies the engine.

Only `numeric`, `parsed`, `exact` observations with V1 `base:1` structure and a valid `known` / `listed` unit assessment can proceed. On explicit selection, compare the full saved structure against the original transcription and the saved assessment against the current source and test. A mismatch blocks calculation. Missing snapshots are never populated. No database writes or conversion audit records are produced.

## Trace

The page pairs recorded value and unit with the destination and derived value. Calculation details include canonical input, multiplier, exact product, test code, revision, parser version, profile, unit registry, suggestion policy, engine, directional rule and source. See [precision and rules](7b2-design-decisions.md). A preview is not a laboratory report.
