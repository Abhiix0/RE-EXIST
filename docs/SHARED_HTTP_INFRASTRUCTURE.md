# Shared HTTP Infrastructure (`reexist.tools.http`)

This module provides the generic, provider-independent asynchronous HTTPX transport shared by `BEFORELIFE` and `AFTERLIFE`.

## Responsibilities

- **Lifecycle & Pooling (`SharedHttpTransport`)**: Wraps `httpx.AsyncClient` with explicit ownership (`owns_client`). Externally injected clients are never closed by `SharedHttpTransport.aclose()`; internally created clients are closed cleanly on exit.
- **Bounded Concurrency & Timeouts (`HttpTransportConfig`)**: Enforces per-transport concurrency via `asyncio.Semaphore(max_concurrent_requests)`, connection pool limits, and explicit request/connect timeouts.
- **Retry Policy (`RetryPolicy`)**: Retries idempotent methods (`GET`, `HEAD`, `OPTIONS`) on configured status codes (`429`, `500`, `502`, `503`, `504`), timeouts, and network errors using exponential backoff with jitter and `Retry-After` (delta-seconds or HTTP-date) support. Non-idempotent methods are not retried unless `allow_unsafe_retry=True`. `asyncio.CancelledError` is always propagated.
- **Security & Size Controls**: Rejects non-`http(s)` URLs, disables automatic redirects by default (`follow_redirects=False`), strips sensitive headers on cross-origin redirects when enabled, redacts sensitive headers/query parameters in exceptions, and enforces `max_response_bytes` while streaming before buffering unbounded bodies.

## Why Provider Behavior Stays Outside

Provider-specific headers (`X-GitHub-Api-Version`), token injection, `Link` or cursor pagination, Stack Exchange `backoff` JSON parsing, and domain-specific error mapping belong in their respective provider adapters (e.g., `reexist.intelligence.github`), not in `reexist.tools.http`.
