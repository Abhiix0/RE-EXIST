# RE:EXIST — P01-B Updated Repository Inspection & Integration Audit

**Audit Date:** 2026-12-10
**Branch:** `feature/beforelife` (`5fefda4`)
**Status:** Audit & Integration Planning Only (No code, contracts, dependencies, or CI modified)

---

## 1. Git and Branch State

- **Active Local Branch:** `feature/beforelife` at `5fefda4` (`Merge branch 'main' of https://github.com/Yashabhi0/RE-EXIST into feature/beforelife`)
- **Uncommitted Local Files:** `docs/beforelife/P01_INTEGRATION_AUDIT.md` (untracked from P01-A)
- **Local Branches:** `feature/beforelife` (`5fefda4`), `main` (`9f7dcb8` locally; `remotes/origin/main` updated via PR #1 `63fb2ae`)
- **Preserved BEFORELIFE History:**
  - `0a3a56a` — `docs(beforelife): complete Phase 0 audit and P00 research deliverables` (**preserved**)
  - `725b90b` — `PO1` (`ARCHITECTURE.md`, `DATA_CONTRACTS.md`, `IMPLEMENTATION_PLAN.md`, `ACCEPTANCE_CRITERIA.md` — **preserved**)
  - `9f7dcb8` — `feat: Base foundation` (**preserved**)

---

## 2. New Commits and Changed Files

Merge `5fefda4` brought in **PR #1 (`63fb2ae`)** from `Abhiix0/feat/afterlife-github-client` (11 commits by `Abhiix0`: `ad3cf74`, `8043cc5`, `28646b1`, `47a5978`, `f429d71`, `f81d15c`, `cdcb55c`, `ac9aba1`, `6e52662`, `532053a`, `507588c`, merged at `63fb2ae`):
- **Added Source (`src/reexist/intelligence/github/`):** `__init__.py`, `config.py`, `transport.py`, `client.py`, `models.py`, `errors.py`, `provenance.py`.
- **Added Tests (`tests/`):** `tests/integration/test_github_client_integration.py` + 9 unit test files (`test_github_{community,config,discovery,history,models,provenance,security,technical,transport}.py`).
- **Updated Config & Docs:** `pyproject.toml` (added `httpx>=0.28,<1.0` and `pythonpath = ["."]`), `uv.lock`, `.env.example`, `docs/GITHUB_INTELLIGENCE.md`, `docs/ARCHITECTURE.md`, `docs/ROADMAP.md`.
- **Formatting Cleanup:** Normalized LF line endings and Ruff formatting across existing `src/` and `tests/` files.

---

## 3. AFTERLIFE Implementation Inventory

- **`src/reexist/intelligence/github/`** (Implemented, Phase A01):
  - `config.py`: `GitHubConfig` (Pydantic `ReexistBaseModel`, `SecretStr` token, HTTPS non-local check, `from_env()`, `redacted_summary()`).
  - `transport.py`: `GitHubTransport`, `GitHubRateLimitState`.
  - `client.py`: `GitHubClient` with async methods: `search_repositories`, `get_repository`, `get_repository_topics`, `list_commits`, `list_releases`, `list_contributors`, `list_forks`, `list_issues`, `list_issue_comments`, `list_pull_requests`, `get_repository_tree`, `get_file_content`, `get_readme`, `get_license`.
  - `models.py`: `GitHubRepository`, `GitHubRepositorySearchResult`, `GitHubIssue`, `GitHubIssueComment`, `GitHubPullRequest`, `GitHubCommit`, `GitHubRelease`, `GitHubContributor`, `GitHubFork`, `GitHubTree`, `GitHubFileContent`, `GitHubLicenseInfo`, `parse_repo_slug`, `validate_repo_path`, `validate_git_ref`.
  - `errors.py`: `GitHubClientError` → `GitHubTransportError` (`GitHubAuthenticationError`, `GitHubPermissionError`, `GitHubNotFoundError`, `GitHubQueryError`, `GitHubRateLimitError`, `GitHubBudgetExhaustedError`, `GitHubTimeoutError`, `GitHubNetworkError`, `GitHubRedirectError`, `GitHubResponseError`).
  - `provenance.py`: `GitHubProvenanceMetadata`, `GitHubRepositorySnapshot`, `collect_repository_snapshot`, `repository_to_evidence`, `commit_to_evidence`, `issue_to_evidence`, `to_investigation_error`.
- **PyPI, OSV, `deps.dev`:** **Not yet implemented** (confirmed in `docs/GITHUB_INTELLIGENCE.md` as Phase A02).
- **`src/reexist/afterlife/`:** Still Phase 00 stub (`__init__.py` only).

---

## 4. Verified GitHub Test Results and Coverage

- **Local Execution Status:** **Blocked on missing `httpx` in local `.venv`.**
  - Running `.venv\Scripts\python.exe -m pytest` produced **10 collection errors** (`ModuleNotFoundError: No module named 'httpx'`) across `test_github_client_integration.py` and the 9 `test_github_*.py` files because `uv sync --locked` has not been run locally since merging `63fb2ae` (and dependency installation is restricted in this audit).
- **Reported vs. Verified:** The previously reported **101 passed, 1 skipped (optional live test gated by `REEXIST_RUN_LIVE_GITHUB_TESTS=1`), ~91% coverage** could **not** yet be independently executed in this audit without syncing `.venv`.
- **Credential Requirement:** Verified by inspection of `docs/GITHUB_INTELLIGENCE.md` and test imports that unit/integration tests use `httpx.MockTransport` and require no credentials; only the optional `live` test requires network/env opt-in.

---

## 5. HTTP Transport Architecture (`GitHubTransport`)

Inspected `src/reexist/intelligence/github/transport.py`:

| Capability | Status in `GitHubTransport` | Exact Implementation |
|---|---|---|
| Async HTTPX transport | **Yes** | `httpx.AsyncClient` (`_ensure_client()`, `aclose()`, `http_transport` injection) |
| Bounded concurrency | **Yes** | `asyncio.Semaphore(self.config.max_concurrent_requests)` |
| Timeouts | **Yes** | `httpx.Timeout(self.config.timeout_seconds)` |
| Retries & backoff | **Yes** | Exponential backoff + jitter (`_compute_backoff()`) on `TimeoutException`, `HTTPError`, `429`/rate-limit, `>=500` |
| Rate-limit tracking | **Yes** | `GitHubRateLimitState` parsed from `x-ratelimit-*` and `retry-after` headers (`_update_rate_limit()`) |
| Request budget | **Instance-local only** | `self._budget_lock` + `self._requests_used >= self.config.request_budget` (`_consume_budget()`) |
| Shared budget propagation | **No** | No external `RequestBudgetTracker` injection; budget is isolated to one `GitHubTransport` instance |
| Pagination | **Yes** | `get_paginated()` follows `Link: <...>; rel="next"` up to `max_pages` with destination validation |
| Structured errors | **Yes** | `GitHubTransportError` subclasses mapped via `to_investigation_error()` |
| Credential isolation | **Yes** | `SecretStr` token; `Authorization` attached only when `_is_same_origin(target_url)` is True |
| Response-size limits | **Yes** | `_enforce_response_size()` checks `Content-Length` and `len(response.content)` against `max_response_bytes` |
| Redirect restrictions | **Yes** | `follow_redirects=False`; `300..399` raises `GitHubRedirectError`; `_validate_destination()` enforces `_base_origin` |
| Provenance & partial results | **Yes** | `provenance.py` (`GitHubRepositorySnapshot`, `collect_repository_snapshot`, `PartialResultInfo`) |

**Generic vs. GitHub-Specific:**
- **Generic (extractable to `reexist.tools.http`):** `AsyncClient` lifecycle, `Semaphore` concurrency, `RequestBudgetTracker`, `_compute_backoff`, retry loop, `_enforce_response_size`, redirect rejection, same-origin auth guard.
- **GitHub-Specific (stays in `intelligence/github/`):** `Accept: application/vnd.github+json`, `X-GitHub-Api-Version`, `x-ratelimit-*` header parsing (`GitHubRateLimitState`), `Link` pagination, `GitHub*Error` mapping.

**Can `GitHubTransport` become the shared transport?**
Not directly as-is because it enforces a single `_base_origin` and GitHub headers/errors, **but its core mechanics (`Semaphore`, retry/backoff, size limit, redirect guard, budget check) should be extracted/shared into `reexist.tools.http`**, or `GitHubTransport` should accept an injected shared `RequestBudgetTracker` from `reexist.tools.http` so we do **not** build a second uncoordinated HTTP client.

---

## 6. Shared Model Compatibility Matrix

`src/reexist/models/` (`enums.py`, `evidence.py`, `investigation.py`) was **not modified** by PR #1. Comparison against `docs/beforelife/DATA_CONTRACTS.md`:

| Concept in `DATA_CONTRACTS.md` | Current Status in `reexist.models` | Required Action |
|---|---|---|
| `EvidenceRecord` / `EvidenceReference` | **Exists** (`evidence.py`) | Add optional `metadata: SourceMetadata \| None = None`, `is_contradictory: bool = False`. |
| `AlternativeSolution` (`ExistingSolution`) | **Exists** (`investigation.py`) | Add optional `solution_type: SolutionType = UNKNOWN`, `pricing_summary: str \| None = None`. |
| `FeasibilityAssessment` (`TechnicalFeasibility`) | **Exists** (`investigation.py`) | Add optional `required_technologies`, `security_considerations`, `estimated_monthly_cost_usd`. |
| `InvestigationResult` | **Exists** (`investigation.py`) | Add optional `beforelife_assessment`, `score_breakdown`, `confidence_assessment`, `opportunity_verdict`. |
| `SourceMetadata`, `ProblemStatement`, `ProblemCluster`, `DemandAssessment`, `CompetitorAssessment`, `MVPPlan`, `OpportunityAssessment`, `ScoreBreakdown`, `ConfidenceAssessment`, `OpportunityVerdict` | **Missing** | Implement as new additive Pydantic v2 models (e.g., `src/reexist/models/beforelife.py`). |
| `ProblemSeverity`, `SolutionType`, `ScoreDimension` | **Missing** | Add to `src/reexist/models/enums.py`. |

All existing `EvidenceRecord`, `FeasibilityAssessment`, `AlternativeSolution`, and `InvestigationResult` constructors and JSON round-trips remain 100% compatible when new fields have defaults (`None` / `default_factory`).

---

## 7. Investigation-Budget Architecture

Currently, `InvestigationBudget(max_requests=50, max_duration_seconds=300, max_tokens=100_000, max_candidates=10, allow_paid_providers=False)` exists in `reexist.models`, while `GitHubTransport` tracks its own `self._requests_used` against `GitHubConfig.request_budget`.

**Proposed Shared Interface (`reexist.tools.budget` / `reexist.tools.http`):**
- Define a `RequestBudgetTracker` protocol (and thread/async-safe `InvestigationBudgetTracker` implementation using `asyncio.Lock` + monotonic clock):
  - `async def acquire(self, *, component: str, cost: int = 1) -> None` (checks `requests_used + cost <= max_requests` and `elapsed <= max_duration_seconds`, raising `BudgetExhaustedError`).
  - `@property def remaining_requests(self) -> int`
- **Ownership & Propagation:**
  - `reexist.tools` owns `RequestBudgetTracker` and `SharedHttpClient`.
  - `GitHubTransport.__init__` accepts optional `budget_tracker: RequestBudgetTracker | None = None` (falling back to its local counter when used standalone in unit tests).
  - All future BEFORELIFE adapters (HN, Stack Exchange, Discourse, Web) receive the **same** `RequestBudgetTracker` instance for an investigation run.

---

## 8. Dependency and Lockfile Status

- `pyproject.toml` now includes `"httpx>=0.28,<1.0"` and `"pydantic>=2.10,<3.0"` in `dependencies`, and `pythonpath = ["."]` in `[tool.pytest.ini_options]`.
- `uv.lock` is updated with `httpx` and its transitive dependencies (`anyio`, `certifi`, `httpcore`, `h11`, `idna`, `sniffio`).
- Local `.venv` has **not** been synced (`uv sync --locked` pending), causing `ModuleNotFoundError: No module named 'httpx'`.
- `trafilatura>=1.8.0`, `ddgs>=8.1.1`, and `pydantic-ai` are **not** yet in `pyproject.toml` (remain deferred to P02 / P04).

---

## 9. Updated CI Baseline

| Check | Previous Baseline (`9f7dcb8`) | Current State (`5fefda4`) | Change |
|---|---|---|---|
| **Ruff Lint** (`ruff check .`) | 4 errors (`E501`, 3× `I001`) | **PASSED (0 errors)** | Fixed by PR #1 |
| **Ruff Format** (`ruff format --check .`) | 21 files unformatted | **PASSED (58 files formatted)** | Fixed by PR #1 |
| **Mypy** (`mypy src`) | Passed (15 files) | **2 errors** (`transport.py:15`, `client.py:12`: missing `httpx` in `.venv`) | Needs `uv sync --locked` |
| **Pytest (Foundation)** | 27 passed, 1 failed (`reexist.dossiers`) | **27 passed, 1 failed** (`reexist.dossiers` still missing) | `reexist.dossiers` still missing |
| **Pytest (GitHub Suite)** | N/A | **10 collection errors** (`No module named 'httpx'`) | Needs `uv sync --locked` |

---

## 10. BEFORELIFE Integration Readiness

| Integration | Readiness | Notes |
|---|---|---|
| **GitHub Issues (per-repo)** | **Ready** | `GitHubClient.list_issues()` + `issue_to_evidence()` already exist. |
| **GitHub Issue Search (global)** | **Gap** | `GitHubClient` has `search_repositories()`, not `/search/issues`. Needs addition in `intelligence/github/` or via agreed extension. |
| **GitHub Discussions** | **Gap** | Requires GraphQL `POST /graphql`; `GitHubTransport` is REST `GET`-only. |
| **Hacker News Algolia** | **Ready to design for P02** | Needs `reexist.tools.http` shared client + `RequestBudgetTracker`. |
| **Stack Exchange v2.3** | **Ready to design for P02** | Needs `backoff` JSON field handling in shared retry/rate-limit policy. |
| **Discourse** | **Ready to design for P02** | Needs conservative per-host `RateLimiter` (429 protection). |
| **Web Search (`ddgs`) & Trafilatura** | **Deferred to P02** | Dependencies not yet added to `pyproject.toml`. |
| **Evidence Normalization & Deduplication** | **Ready to design for P02** | `reexist.evidence` is a stub; `provenance.py` provides patterns to align with. |

---

## 11. Remaining Architectural Gaps

1. **`src/reexist/dossiers/__init__.py` is still missing** (the sole remaining foundation test failure).
2. **No shared `RequestBudgetTracker` or `reexist.tools.http` layer yet** (`GitHubTransport` budget is instance-local).
3. **Global GitHub Issue Search (`/search/issues`) & Discussions (GraphQL)** not yet supported in `GitHubClient`.
4. **BEFORELIFE domain contracts** (`ProblemStatement`..`OpportunityVerdict`) not yet added to `reexist.models`.
5. **PyPI / OSV / `deps.dev` adapters** not yet implemented in `reexist.intelligence` (Phase A02).

---

## 12. Recommended P01 Implementation Sequence

1. **Sync local environment (`uv sync --locked`)** and independently verify the 101 GitHub tests + coverage + `mypy src`.
2. **Create `src/reexist/dossiers/__init__.py` stub** so the foundation test suite reaches 100% pass.
3. **Implement approved shared contract extensions in `src/reexist/models/`** (`enums.py`, `evidence.py`, `investigation.py`, `beforelife.py`) + unit/integration contract tests.
4. **Implement `RequestBudgetTracker` + shared HTTP primitives in `reexist.tools.http`** (and coordinate with Abhi to inject `RequestBudgetTracker` into `GitHubTransport`).
5. **Begin P02** only after steps 1–4 pass all CI checks (`ruff`, `mypy`, `pytest`).

---

## 13. Ownership Boundaries

- **Abhi (AFTERLIFE):** `intelligence/github/` (including any `/search/issues` or `budget_tracker` hook migration), PyPI/OSV/`deps.dev`, `afterlife/`, `memory/`, `cli/`.
- **Developer B (BEFORELIFE):** `beforelife/`, web/HN/SE/Discourse adapters in `tools/`, `agent/`, `scoring/`, `dossiers/`.
- **Joint:** `reexist.models`, `reexist.tools.http` / `RequestBudgetTracker` interface, `reexist.evidence`, cross-foundation integration tests.

---

## 14. Risks and Blockers

1. **Local `.venv` out of sync with `uv.lock`**: Blocks running the GitHub test suite and causes 2 `mypy` errors until `uv sync --locked` is executed.
2. **Budget fragmentation**: Without `RequestBudgetTracker` injection into `GitHubTransport`, multi-source investigations could exceed `InvestigationBudget.max_requests`.
3. **GitHub Discussions GraphQL gap**: `GitHubTransport` is `GET`-only; Discussions discovery in `BL-01` will need either a GraphQL helper in `intelligence/github/` or scoped deferral to REST `/search/issues` in MVP.
