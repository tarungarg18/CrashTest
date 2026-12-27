# Product engineering milestones

1. Record the current bundle and cold-context Chrome measurements. Split route modules, preserve direct URLs and history, defer inspectors and add cancellable deduplicated metadata reads.
2. Add local persisted verification jobs around the shared decision service. Record real stages, retain request identity across reconnects, expose cooperative cancellation and bounded admission. Keep synchronous API compatibility.
3. Replace the existing sliding window with configurable endpoint policies, bounded buckets and concurrency controls. Add private operational counts and correlation IDs.
4. Index SQLite histories, add stable bounded query endpoints and use them in the workspace. Preserve legacy endpoints. Test WAL on local SQLite.
5. Provide deterministic E2E using a separate loopback fixture server with its own temporary database. Keep live-source smoke commands separate. Test failure states and capture their actual screens.
6. Run backend, browser, build and replay checks. Measure the citizen page again and document limitations. Supersede evaluation metadata when the backend digest changes. No held inference is authorized.

Each milestone depends on the prior contracts and tests. Retain existing navy and teal tokens and archived scientific evidence.
