# Phase 7A.1 — Synthetic acceptance cases

Future test specifications, not execution results or laboratory guidance. Review against the [contract](7a1-data-contract.md). These fictional profiles do not change the catalogue.

## A. Parser examples for 7A.3

Use parser V1 and these profile abbreviations:

- B = `base:1` (exact and bound).
- R = `demo-range:1` (base plus intervals).
- Q = `demo-category:1` (qualitative `Negative` → `negative`, `Not detected` → `not_detected`, `1` → `code_one`; ordinal `Trace` → `trace`, `2+` → `grade_2`; unavailable `Pending` → `pending`, `Not performed` → `not_performed`).
- C = `demo-composite:1` (declares `A:1/B:2` composite).

N = numeric, Qlt = qualitative, T = text, — = blank classification. Assert exact raw equality, unchanged classification and selected parser and rule versions. A shape denotes `parsed`. Other attempt statuses require no kind, operator, number, endpoints or code. Repeat the same inputs to check determinism.

| ID | Raw source | Kind | Profile | Expected outcome |
| --- | --- | --- | --- | --- |
| A01 | `12.50` | N | B | exact `12.5`; raw retains final zero |
| A02 | `<0.01` | N | B | bound `lt`, `0.01` |
| A03 | `>=200` | N | B | bound `ge`, `200` |
| A04 | `Negative` | Qlt | Q | qualitative `negative` |
| A05 | `Trace` | Qlt | Q | ordinal `trace` |
| A06 | `2+` | Qlt | Q | ordinal `grade_2` |
| A07 | `3-5` | N | R | range `3`, `5` |
| A08 | `Not detected` | Qlt | Q | qualitative `not_detected` |
| A09 | `Pending` | N | Q | unavailable `pending` |
| A10 | `Not performed` | Qlt | Q | unavailable `not_performed` |
| A11 | `1` | Qlt | Q | qualitative `code_one`; not exact |
| A12 | `12.50` | T | B | text; no numeric payload |
| A13 | `≤ ۰۰۵.۲۰` padded with two spaces on each side | N | B | bound `le`, `5.2`; retain original padding and digits |
| A14 | `-0.00` | N | B | exact `0` |
| A15 | `3-5` | N | B | ambiguous/context_required |
| A16 | `Trace` or `2+` | Qlt | B | ambiguous/context_required |
| A17 | `12` | — | B | ambiguous/context_required |
| A18 | `12` | Qlt | B | conflict/classification_mismatch |
| A19 | `5-3` | N | R | unsupported/reversed_range |
| A20 | `A:1/B:2` | Qlt | C | unsupported/composite; no child rows |
| A21 | `1e3`, `1,5`, `12 mg`, `.5`, `5.` | N | B | unsupported/syntax for each |
| A22 | `0.` then 38 zeroes then `1` | N | B | unsupported/precision_limit |
| A23 | `-` then 38 nines, a period and 38 more nines | N | B | exact, all digits unchanged through SQLite |
| A24 | whitespace only | N | B | reject required input before derivation; unused blank report rows remain skippable |

Also exercise signed bounds, Arabic-Indic digits, equal endpoints, a profile excluding bounds and two permitted meanings for one token. The last two require `conflict/profile_mismatch` and `ambiguous/multiple_matches` respectively. Unknown configuration is an error, not a successful parse.

## B. Integration scenarios for later phases

| ID | Exercise | Required assertion |
| --- | --- | --- |
| B01 | Upgrade synthetic standalone, linked, replaced, voided and unclassified rows | All derived fields NULL; original values, links, actors, revisions and event JSON unchanged. |
| B02 | Open legacy result after catalogue or parser update | No writes, new audit event or change to baseline plot eligibility. |
| B03 | Load old snapshot and correct only notes | Missing keys tolerated; no derived payload added or refreshed. |
| B04 | Correct numeric `12.5` to qualitative `Negative` on a single test whose profile permits both | Clear every numeric field; one revision increment and attributed before/after event. |
| B05 | Change parsed result to ambiguous | Clear obsolete fields on disk, not just in memory; retain new attempt provenance. |
| B06 | Force invalid payload, stale correction or audit failure | No partial result, revision increment or success event. Reject a bound without operator and an exact result with a code. |
| B07 | Compare single and grouped entry, replay, then change reviewed rule version | Same structure for identical inputs; no duplicate; changed review requires fresh confirmation. |
| B08 | Void a row after replacement review; retry after fresh review | Stale attempt rolls back; valid successor uses its own input and leaves earlier void history intact. |
| B09 | Mix legacy, exact, bound, interval and ordinal results | Same History and Comparison decisions; only otherwise eligible exact points and eligible legacy values are plotted. |
| B10 | Export current and replaced reports | Preserve raw current text and eligible history, omit retired values and refuse replaced report export. |
| B11 | Revoke audit access and reopen historical views | No protected reason or snapshot leaks; permitted writes still create attributed events. |
| B12 | Use isolated inconsistent replacement links in either direction | Retain 6C.7 refusal and identifier protection; no foreign structured payload returned. |

Use synthetic fixtures only. These future checks are separate from operator review of the 7A.1 documentation diff.
