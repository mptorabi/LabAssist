# Phase 6C.3 — Data contract

`SubmissionReceipt.nonce` is a UUID primary key. The table contains no clinical fields, user references, payload hashes or timestamps. No backfill, automatic cleanup or default model permissions are introduced.

Each entry GET issues a `submission_token` signed for the actor, URL patient and entry kind. Preserve it through draft and review actions. A valid save requires one token with a valid signature and age at most 86,400 seconds. An otherwise valid save with an invalid, missing, expired or consumed token returns HTTP 409; successful creation redirects.

A warning returns HTTP 200 with `review_proof`. Submit exactly one `confirm_similar=yes` and one current proof. The HMAC covers the token, cleaned header, ordered proposed result rows and matching report IDs and revisions (or a null marker without report read permission). Missing or stale confirmation while a warning applies returns review without committing. Confirmation is not a separate audit record.
