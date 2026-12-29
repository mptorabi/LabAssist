# 7B.2 — Design decisions and rule inventory

## Direct, test-specific rules

`conversion:1` indexes only `ACTIVE` entries by `(test code, source key, destination key)`. No automatic reverse, fallback, path search or use of user-supplied arithmetic. Catalogue membership is necessary, never sufficient. Duplicate identifiers or directions, missing references, unknown units, non-positive or non-finite factors and incompatible families are rejected at registration.

| Rule | Test | Direction | Exact multiplier | Reference pair |
| --- | --- | --- | --- | --- |
| HGB-DL-L:1 | CBC_HGB | g/dL → g/L | 10 | 13.5 → 135 |
| HGB-L-DL:1 | CBC_HGB | g/L → g/dL | 0.1 | 135 → 13.5 |

Source: [BIPM, SI Brochure, 9th edition](https://www.bipm.org/en/publications/si-brochure), sections 3 and 4 (SI prefixes and litre). One decilitre is one tenth of a litre. The same mass per decilitre corresponds to ten times the numerical concentration per litre. These are exact scale changes, not empirical factors or clinical limits.

## Candidates deliberately excluded

- `CBC_MCHC` shares the symbols but not the test identity. No inheritance from Hemoglobin.
- `mg/dL ↔ mg/L`: no `mg/L` identity in the pinned V1 unit registry.
- `10^9/L ↔ 10^3/µL`: equivalent scales do not create an approved test-specific direction.
- `% ↔ L/L`: V1 distinguishes proportion from volume ratio. Do not bridge families using a generic percent rule.
- `mg/dL ↔ mmol/L` or `µmol/L`: require the exact analyte, chemical form, independently reviewed source, reference pairs and precision policy. No such rule is active. The artificial coefficient in the isolated lookup test is not a clinical conversion.

To withdraw a direction remove it from `ACTIVE`. For new or revised rules, document the scientific source, review both directions independently, assign new versioned identifiers, review engine versioning and extend all boundary/reference cases. Structural checks do not verify scientific correctness.

## Numeric policy

The engine supports multiplication only, with zero intercept. V1 accepts at most 38 integer and 38 fractional digits after normalization. Factors have at most 20 coefficient digits and absolute exponent at most 20. A local 100-digit Decimal context covers the product without relying on the caller's precision. No binary floats.

Display uses `ROUND_HALF_EVEN` to three fractional places, omitting trailing fractional zeros. For example, 1.2345 displays as 1.234 and 1.2355 as 1.236. If rounding would hide a nonzero quantity, show it exactly. Display precision is not measurement uncertainty. Never feed the display back into the engine.

## Lifecycle

Each request uses the current saved observation, not a client-side copy. Corrections are reflected on reload. An already open tab is not live; reload after edits. Disabling preview requires no data rollback. Historical records without snapshots stay untouched.
