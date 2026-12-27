# Product engineering and local operation

The implementation continues from 159ff31. The citizen entry is eager, while the lab and integration/evidence modules load through React.lazy and Suspense. Same-origin workspace links use browser history. Modified clicks, external destinations, exports and hash links retain native behavior. Direct URLs still use the existing server fallback. Detailed JSON is rendered on expansion. History tables are bounded by server pages. Meters and the small per-run profile tables retain the existing rendering.

## Requests and processing

Citizen and Live Guard submit to POST /v1/jobs/respond, /check or /control and poll GET /v1/jobs/{id}. The synchronous endpoints remain compatible. Jobs use the same store.once decision identity as synchronous requests. GET /v1/job-requests/{requestId} reconciles a submission whose response was lost. A completed job returns a decision ID and the client then retrieves the checked decision. Job events contain stages and timestamps, without intermediate model output.

The gate emits observed start/completion events for generation, source checks, claim extraction, constraint evaluation and optional repair. Source verification precedes extraction in this implementation. The worker records persistence only after the immutable decision is saved. A provider error can leave a started stage incomplete while the saved decision is ERROR. Stopping monitoring aborts browser requests. Backend cancellation is cooperative at stage boundaries and can consume the already active provider call. A late cancellation after decision persistence returns the saved result. Restarted unfinished jobs become interrupted and require reconciliation. Automatic paid retry is disabled.

Job polling and legacy APIs share optional GATE_KEY enforcement. This is a trusted local workspace with shared history. Bind to 127.0.0.1 with one server worker. Multi-process admission, distributed throttling and public deployment remain outside the reviewed scope.

## Load and persistence controls

The existing sliding window now has separate RATE_GENERATE, RATE_VERIFY, RATE_EXPERIMENT, RATE_REFRESH, RATE_READ and RATE_EXPORT settings. Defaults per minute are 12, 40, 4, 2, 180 and 30. They use the connection peer and ignore forwarded headers. Static assets and ordinary HTML requests are excluded from the service limiter. The table is capped at 1,024 client/category buckets and old entries expire. A full table rejects new buckets. Windows and admission updates use locks. HTTP 429 includes Retry-After and a machine code.

At most two verification jobs/synchronous creations are admitted and one experiment can be queued or running. The provider itself acquires its single slot without waiting. Concurrent overload can therefore cause an operational provider-busy result or an explicit admission rejection. The limits bound queueing, rather than guaranteeing simultaneous model service. Jobs and experiments release reservations on worker completion and setup failure.

SQLite retains its artifacts table and legacy endpoints. It adds indexes on kind/ID and kind/date/ID, WAL and an eight-second busy timeout. Migration tests preserve an existing row. Keep databases on a local filesystem. Use SQLite backup facilities when copying a live WAL database. GET /api/history supports kind, limit, offset, verdict, origin and query. Pages sort by stored date and ID. Offsets can shift when another request inserts an artifact. Workspace pages use bounded reads, and a direct older run gets its statistics through /api/run-metrics/{id}. Legacy unpaginated APIs remain for existing clients. Aggregated populations select the metadata needed for their counts. The aggregate scan is still proportional to history size, with a three-second cache invalidated by local writes.

Metadata caching is limited to provider status and workspace summaries. Source observations retain the existing reviewed hashes, approved URLs, TTL and repeat validity checks. Metadata caches never authorize a gate verdict.

## Interface and health

Page skeletons, real job stages, spinner buttons, retry actions, notifications, expandable metadata and an error boundary use the established tokens. Motion respects prefers-reduced-motion. Error, warning and success feedback reflects actual outcomes. Settings contains operational HTTP counters, bounded latency samples, active work, source observation times and provider cost availability for a recent decision sample. These are separate from independent scores. Structured console logs contain a generated correlation ID, endpoint category, method, HTTP status and elapsed milliseconds. They omit paths, inputs and credentials.

## Validation and screenshots

Run the full Python tests with `python -m pytest tests -q`. The explicit directory excludes temporary clean-install worktrees.

For deterministic E2E, build the frontend, set CRASH_E2E_FIXTURES=1 in PowerShell and run npm.cmd --prefix frontend test. Playwright starts scripts/e2e_server.py on loopback port 8040. That module uses temporary SQLite storage and authored providers/source observations. It is a separate executable and the normal application cannot enable it through configuration. Every fixture decision carries origin fixture_e2e and a test label. Fixture screenshots cover loading, checked guidance, repair, review, cooldown and disconnection at desktop and mobile widths.

For genuine local testing, unset CRASH_E2E_FIXTURES, start Qwen and a normal app with a separate DATABASE, set CRASH_TEST_URL, then run the same suite. Fixture-only cases are explicitly skipped. The source smoke command is python scripts/live_source_smoke.py followed by a new output path. It issues only approved GETs, retains observations and exits with code 2 when evidence is unavailable or changed. This is independent of the authored unavailable/stale/changed UI tests.

The [artifact folder](../evidence/product-polish) includes paired browser measurements and live-source observations. Earlier measurement files preserve intermediate results, including the slower fully lazy citizen entry. performance-verified-paired.json measures the selected eager citizen entry. Gzip counts are calculated sizes. The loopback server transfers uncompressed JavaScript. Five local pairs cannot establish performance on other machines or networks.

The revised evaluation configuration is in evaluation/v3. It binds the changed backend while preserving the scientific protocol and sealed dataset hashes. Budget approval and human annotations remain pending. No paid held inference was executed.

## Reproduce the paired startup measurement

Create an isolated worktree at 159ff31 with git worktree add --detach tmp/perf-baseline-159 159ff31. Run npm ci and npm run build in its frontend folder. Serve that checkout on 127.0.0.1:8044 and the current build on 127.0.0.1:8042. From the main workspace run node scripts/performance_pair.cjs followed by a new output filename. The script alternates five baseline/current pairs in new browser contexts. Both servers use the same installed local model and Chrome.
