# Phase 6C.2 — Design decisions

Compare calendar days, not instants. Validate effective dates in the batch view and recheck at the audited write boundary. Catch late date errors outside the transaction to roll back both records and audit events. For linked conflicts, return a generic message rather than disclosing hidden dates.

Preserve legacy conflicts when the inputs to a rule are unchanged. A changed birth date must remain consistent with existing tests and reports; a changed issue date must accommodate linked results. Raw ORM writes bypass model validation; use the audited service. This is not a database constraint or a guarantee against every concurrent write.
