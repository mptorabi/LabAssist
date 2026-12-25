# Phase 7A.4 — Entry preview data contract

`entry_preview(row)` accepts a validated row with a saved `lab_test`, the reported `value` and the submitted `result_kind`. It calls `derive(value, result_kind, lab_test.pk)` with the offline V1 base rules. Units, reference ranges, patient details and notes are not parser inputs.

| Source example | Classification | Display, alongside unchanged source |
| --- | --- | --- |
| `12.50` | numeric | Exact number: `12.5` |
| `≤۱۲.۵۰` | numeric | Bound, not an exact number: `≤ 12.5` |
| `<tag>` | text | Text as reported; escape the source as HTML |
| `42` | not classified | Ambiguous; more context needed |
| `2,1` | numeric | Unsupported; no inferred decimal separator |
| `42` | qualitative | Conflict; check classification and transcription |

The output is a display dictionary: `label` and optional `display`, or `warning`. It is not a model payload. Do not add it to a signed challenge, a hidden field, an audit event or an export. A preview is not consent to save.

Single entry posts the original fields and token again. Grouped review adds `preview` only to display copies after challenge construction. On save, validate the submitted source again. Ignore supplied parser fields. Preserve raw value spacing and digits; all structured storage fields remain NULL on newly created results. Do not modify existing rows to populate them.
