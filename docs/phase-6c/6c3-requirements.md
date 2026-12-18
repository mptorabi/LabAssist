# Phase 6C.3 — Requirements

1. A form can produce at most one committed creation, even if replayed with changed values. Separate forms may record equal observations.
2. Validation failures, draft actions, review and failed transactions must not consume the form or leave partial clinical or audit writes.
3. Check similar reports for the same patient at review and again at save. Never merge, overwrite or delete a candidate. Require explicit confirmation when warned, including direct save attempts.
4. Preserve existing authorization, CSRF checks and temporal validation. Do not reveal report existence to users without report read access.
5. Scope: web creation only. This is not retrospective deduplication or a uniqueness constraint on clinical data.
