# 7B.4 — Display and export contract

## Request and scope

`display_unit` is a GET parameter, not a stored preference. Omit it or send one empty value for recorded units; otherwise send exactly one of `g_dl` or `g_l`. Duplicate or unknown values return HTTP 400 for History and PDF; Comparison shows a field error with no results. Comparison selects one to four tests from this patient's active results, with optional inclusive start and end dates.

`trend_source` takes an already authorized, patient-scoped queryset. Active rows only; superseded reports are excluded. A result linked to another patient's report may remain visible as the first patient's unplotted observation without foreign report labels. No foreign context is used to calculate it. Hidden report labels still separate groups. Conditions requiring unavailable report facts cannot be assumed satisfied.

## Measurement and chart

`Measurement` separates status/reason, recognized symbol (`standard`), display unit (`axis`), exact decimal text (`exact`), conversion rule identifier (`rule`) and plot veto (`blocked`). Direct values need no conversion rule. A converted value is not a new result. The active [7B.2 rules](7b2-data-contract.md) are directional: CBC_HGB g/L to g/dL uses `HGB-L-DL:1` × 0.1; g/dL to g/L uses `HGB-DL-L:1` × 10. No transitive or inferred reverse operation. Other tests retain their units.

Reviewed measurements require a consistent listed unit and verified exact numeric base:1 structure. Unreviewed legacy or custom results can retain conservative recorded-label plotting under existing checks, not membership in reviewed groups. A requested Hemoglobin conversion without evidence must not silently fall back onto the requested axis. Inconsistent reviews are blocked.

Group by patient scope, test ID, classification, axis, exact nonempty specimen and laboratory labels. Recorded-only groups also distinguish raw range text. Reviewed groups may span different reported limits. A group needs at least two eligible points. Plot plain decimals only, zero or absolute magnitude from 1e-12 to 1e12 inclusive, checking both original and display values. Do not connect, average or interpolate points. Table entries and reasons remain authoritative; tick rounding is visual only.

## References and PDF

Apply [7B.3 evaluation](7b3-data-contract.md) per observation independently of chart eligibility and display conversion. Show reported text, printed flag and calculated position separately. When range/unit pairs differ refer to individual rows. A common range on a converted axis retains its original result unit; explicit units inside the source range remain authoritative.

The default PDF contains recorded content only. A valid nonempty target opts into a separate calculation block per result, including reference decisions for other tests. Both paths use the current report and at most 100 earlier active rows across matching test IDs, strictly before each test's earliest date in that report, newest first. The count precedes slicing. No same-day history or current-report duplicates. PDF requires report access; wrong patient/report pair: 404; replaced or inconsistent report: 409; unsupported font character: 422. Protect downloaded files separately from browser cache controls.
