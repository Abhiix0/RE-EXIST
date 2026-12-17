# Investigation runtime review

`reexist.runtime.InvestigationRuntime` supplies the production factories to the
single `AgentOrchestrator`. The parent owns an absolute deadline, a request
counter, and a maximum for response bytes. Child counters charge the parent
before each attempt, preserving per-provider accounting. Provider retries
and pagination use those same request counters. Repository discovery verifies
one candidate per slug and can send one verified dormant lead into AFTERLIFE.

BEFORELIFE inference goes through its existing model runtime. It inherits the
child request counter and token allocation. The model provider owns actual
tokenization and may omit usage on failed calls. Third-party web search
accounts each invocation. Internal network operations in DDGS are opaque to
RE:EXIST and are bounded by the adapter's invocation and result limits.
GitHub file and decoded response size checks still apply. The request and byte
counters in `tools/budget.py` and `afterlife/investigation/runtime.py` are the
paths to review.

SQLite migration 3 adds optional foundation snapshots to the same
investigation row. Request, result, evidence, and details are written in the
parent transaction. Older rows remain readable. Use `dossiers.saved.load_dossier`
for provider-free regeneration. The fixture checks cover migration from
schema 2, replay, failure, cancellation, parent exhaustion, and resource
cleanup. Run `uv run pytest tests/unit/test_investigation_runtime.py
tests/unit/test_cross_lifecycle_research.py tests/unit/test_afterlife_runtime.py`.
