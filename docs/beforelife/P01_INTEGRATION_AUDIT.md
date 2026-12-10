# RE:EXIST — P01-A Integration Readiness Audit

**Audit Date:** 2026-12-10
**Branch:** `feature/beforelife`
**Status:** Audit Only (No code, contracts, dependencies, or CI files modified)

---

## 1. Git and Branch State

- **Active Local Branch:** `feature/beforelife` (`725b90b`)
- **Working Tree:** Clean (`nothing to commit, working tree clean`)
- **Local Branches:**
  - `feature/beforelife` → `725b90b` (`PO1`)
  - `main` → `9f7dcb8` (`feat: Base foundation`)
- **Commit History on `feature/beforelife`:**
  - `725b90b` — `PO1` (adds 4 P01 docs under `docs/beforelife/`)
  - `0a3a56a` — `docs(beforelife): complete Phase 0 audit and P00 research deliverables` (P00 preserved)
  - `9f7dcb8` — `feat: Base foundation`
  - `3fb60a2` — `first commit`
- **Remote `origin` (`https://github.com/Yashabhi0/RE-EXIST.git`) via `git ls-remote origin`:**
  - `HEAD` → `9f7dcb8c086fdc33a0e6a48481511d16192b2669`
  - `refs/heads/main` → `9f7dcb8c086fdc33a0e6a48481511d16192b2669`
  - `refs/heads/feature/beforelife` → `0a3a56a1d1ee789e3e9d0224662beea983290b89` (local `725b90b` is ahead by 1 commit, unpushed)
- **AFTERLIFE GitHub Intelligence Availability:**
  - **NOT PRESENT** in the local repository, local branches, or remote `origin` refs.
  - `src/reexist/intelligence/` contains only the Phase 00 stub `__init__.py`.
  - No `src/reexist/intelligence/github/` (`config.py`, `transport.py`, `client.py`, `models.py`, `errors.py`, `provenance.py`) or GitHub intelligence test suite is accessible in this workspace or on `origin`.
  - Consequently, the reported **101 passing tests, 1 skipped live test, and ~91% coverage cannot be independently verified** until the AFTERLIFE developer pushes their branch to `origin`.

---

## 2. Existing Implementation Inventory

| Path | Status | Observed Contents |
|---|---|---|
| `src/reexist/models/` | **Implemented (Provisional)** | `enums.py` (11 `StrEnum`s), `evidence.py` (`ReexistBaseModel`, `utc_now`, `EvidenceReference`, `EvidenceRecord`), `investigation.py` (`InvestigationBudget`, `InvestigationRequest`, `FeasibilityAssessment`, `AlternativeSolution`, `Risk`, `InvestigationError`, `PartialResultInfo`, `InvestigationResult` with `@model_validator`). |
| `src/reexist/cli/__init__.py` | **Minimal Stub** | `main()` prints `RE:EXIST v0.1.0 (foundation)` and returns `0`. |
| `src/reexist/afterlife/__init__.py` | **Stub** | Docstring only. |
| `src/reexist/beforelife/__init__.py` | **Stub** | Docstring only. |
| `src/reexist/intelligence/__init__.py` | **Stub** | Docstring only (no `github/`, `pypi/`, `osv/`, or `deps_dev/` modules present). |
| `src/reexist/tools/__init__.py` | **Stub** | Docstring only (no HTTPX transport, rate limiter, or budget tracker present). |
| `src/reexist/evidence/__init__.py` | **Stub** | Docstring only. |
| `src/reexist/scoring/__init__.py` | **Stub** | Docstring only. |
| `src/reexist/config/__init__.py` | **Stub** | Docstring only. |
| `src/reexist/memory/__init__.py` | **Stub** | Docstring only. |
| `src/reexist/agent/__init__.py` | **Stub** | Docstring only. |
| `src/reexist/dossiers/` | **Missing** | Directory does not exist; causes `tests/unit/test_imports.py` to fail on `reexist.dossiers`. |

**Existing Contract Guarantees Verified:**
- **Unknown vs. Negative:** `FeasibilityStatus.UNKNOWN` != `INFEASIBLE`; `is_license_compatible: bool | None`; `ClaimEpistemicStatus.MISSING_INFORMATION` distinct from negative claims; `ConfidenceLevel` separate from `opportunity_score`.
- **Provenance:** `EvidenceRecord` requires `evidence_id`, `investigation_id`, `source_url` (`AnyUrl`), `source_type` (`SourceType`), `retrieved_at` (`AwareDatetime`), `claim`, `extract`, `epistemic_status`, `reliability`.
- **Partial Results:** `InvestigationStatus.PARTIAL` enforces `partial_info.is_partial=True` and preserves `errors: list[InvestigationError]` + collected `evidence`.
- **Budget Model:** `InvestigationBudget` exists in `investigation.py` (`max_duration_seconds=300`, `max_requests=50`, `max_tokens=100_000`, `max_candidates=10`, `allow_paid_providers=False`), **but no runtime budget tracker or HTTP transport exists yet in the repo**.

---

## 3. Shared Contract Change Matrix

All additions are **purely additive** with optional defaults (`None` / `default_factory`) so existing constructors, Phase 00 tests, JSON round-trips, and AFTERLIFE contracts remain 100% backward-compatible:

| Target | Change Type | Exact Proposed Additions | Backward Compatibility |
|---|---|---|---|
| `enums.py` | Additive Enums | `ProblemSeverity`, `SolutionType`, `ScoreDimension` | Zero impact on existing enums. |
| `evidence.py` | New Model + Additive Fields | Add `SourceMetadata`. On `EvidenceRecord`: add `metadata: SourceMetadata \| None = None`, `is_contradictory: bool = False`. | Existing `EvidenceRecord(...)` calls remain valid; `extra="forbid"` preserved. |
| `investigation.py` | Additive Optional Fields | On `AlternativeSolution`: `solution_type: SolutionType = SolutionType.UNKNOWN`, `pricing_summary: str \| None = None`. On `FeasibilityAssessment`: `required_technologies: list[str] = []`, `security_considerations: list[str] = []`, `estimated_monthly_cost_usd: float \| None = None`. On `InvestigationResult`: `beforelife_assessment: OpportunityAssessment \| None = None`, `score_breakdown: ScoreBreakdown \| None = None`, `confidence_assessment: ConfidenceAssessment \| None = None`, `opportunity_verdict: OpportunityVerdict \| None = None`. | AFTERLIFE calls leave `beforelife_assessment=None`; existing `make_completed_result()` / `make_partial_result()` fixtures pass unchanged. |
| `beforelife.py` *(or `investigation.py`)* | New Typed Models | `ProblemStatement`, `ProblemCluster`, `DemandAssessment`, `CompetitorAssessment`, `MVPPlan`, `OpportunityAssessment`, `ScoreBreakdown`, `ConfidenceAssessment`, `OpportunityVerdict`. | Pure Pydantic v2 (`ReexistBaseModel`), `AwareDatetime`, no `0.0`/`False` coercion for unknowns. |

---

## 4. HTTP Integration Boundary

Since `src/reexist/intelligence/github/` is not yet in this repository, **Abhi owns migrating his GitHub transport** once pushed, and **BEFORELIFE will not rewrite or duplicate GitHub/PyPI HTTP logic**.

**Proposed Shared Interface in `reexist.tools.http` (Protocol + Shared Client):**

```text
reexist.tools.http
├── RequestBudgetTracker (Protocol / concrete tracker bound to InvestigationBudget)
├── RetryPolicy (max_retries, backoff_base, respect Retry-After & JSON backoff field)
├── RateLimiter (per-host token bucket / semaphore for bounded concurrency)
├── HttpSecurityPolicy (https/http only, SSRF private-IP block, max_response_bytes, redirect cap, header/query secret redaction)
└── AsyncHttpClient (wraps httpx.AsyncClient; injects budget tracker, timeouts, concurrency, retries, security policy)
```

- **Migrated by AFTERLIFE Developer (Abhi):** `src/reexist/intelligence/github/transport.py` adopts `reexist.tools.http.AsyncHttpClient` (or implements its `HttpTransport` protocol) so GitHub REST/GraphQL calls share the investigation budget and credential-redaction rules.
- **Consumed by BEFORELIFE (`reexist.beforelife`):**
  - Uses `reexist.tools.http.AsyncHttpClient` for HN Algolia, Stack Exchange v2.3, Discourse, and Trafilatura web fetches.
  - Uses `reexist.intelligence` public read-only query functions/protocols for GitHub Issues/Discussions and PyPI searches (never duplicating GitHub auth or rate-limit logic).

---

## 5. Investigation-Budget Architecture

A single `RequestBudgetTracker` instance is created per `InvestigationRequest` from `request.budget` (`InvestigationBudget`) and passed down through `reexist.agent` to **all** adapters (`beforelife`, `intelligence`, `tools`):

1. **Before every outbound HTTP call** (GitHub, PyPI, HN, Stack Exchange, Discourse, web search/fetch): `tracker.acquire_request(component=...)` checks `requests_used < budget.max_requests` and `elapsed < budget.max_duration_seconds`.
2. **On exhaustion:** Raises `BudgetExhaustedError` (caught by `beforelife.pipeline` / `agent.orchestrator`), transitions result to `InvestigationStatus.PARTIAL` with `PartialResultInfo(is_partial=True, budget_exhausted=True, ...)`, and preserves all evidence collected so far.
3. **Paid-provider gate:** `budget.allow_paid_providers=False` (default) blocks any adapter or LLM provider marked as paid at config/startup time.
4. **Token & candidate caps:** `budget.max_tokens` and `budget.max_candidates` are enforced in `reexist.agent` and `beforelife.pipeline` respectively.

---

## 6. CI Baseline and Failures (Independently Verified)

Executed on `feature/beforelife` (`725b90b`) using `.venv\Scripts\`:

| Check | Command | Result | Details |
|---|---|---|---|
| **Mypy** | `.venv\Scripts\mypy.exe src` | **PASSED** | `Success: no issues found in 15 source files` |
| **Pytest** | `.venv\Scripts\python.exe -m pytest` | **FAILED (27 passed, 1 failed)** | `tests/unit/test_imports.py::test_package_modules_import_cleanly[reexist.dossiers]` → `ModuleNotFoundError: No module named 'reexist.dossiers'` |
| **Ruff Lint** | `.venv\Scripts\ruff.exe check .` | **FAILED (4 errors)** | 1× `E501` (`src/reexist/models/investigation.py:116`, 101 > 100 chars); 3× `I001` unsorted imports (`tests/conftest.py`, `tests/integration/test_cross_foundation_compatibility.py`, `tests/unit/test_contracts.py`) |
| **Ruff Format** | `.venv\Scripts\ruff.exe format --check .` | **FAILED (21 files)** | Windows CRLF vs. LF line endings across 21 files + line 116 wrap in `investigation.py` |
| **GitHub Intel Tests** | N/A | **NOT VERIFIABLE** | `src/reexist/intelligence/github/` and its tests are not present in local or remote repo |

*Note: All 4 failures above are pre-existing on `main` (`9f7dcb8`), not introduced by P00 or P01.*

---

## 7. Dependency Status

Inspected `pyproject.toml` and `uv.lock`:
- **Currently installed runtime dependency:** `pydantic>=2.10,<3.0` only.
- **`httpx`:** **Not yet installed** or in `uv.lock` (commented out in `pyproject.toml` as planned).
- **Minimal Proposed Additions (Do Not Install Until Approved/Phase):**
  - **P01/P02 Shared HTTP & Web:** `httpx>=0.29.0` (BSD-3-Clause), `trafilatura>=1.8.0` (Apache-2.0; latest `2.4.0`), `ddgs>=8.1.1` (MIT).
  - **P04 Agent Orchestration (Deferred):** `pydantic-ai>=1.107.12` (MIT). Do **not** add in P01/P02.

---

## 8. Ownership Matrix

| Component | Owner | Migration / Implementation Responsibility |
|---|---|---|
| `reexist.models` | **Shared (Joint)** | Dev B proposes P01 PR; Abhi & Dev B co-approve before locking. |
| `reexist.tools.http` | **Shared (Dev B proposes)** | Dev B implements generic `AsyncHttpClient`, `RateLimiter`, `RetryPolicy`, `RequestBudgetTracker`; Abhi reviews. |
| `reexist.intelligence.github` | **Abhi (AFTERLIFE)** | Abhi pushes existing implementation & migrates `transport.py` onto `reexist.tools.http`. |
| `reexist.intelligence` (PyPI/OSV/deps.dev) | **Abhi (AFTERLIFE)** | Abhi owns adapters and exposes read-only query interfaces for BEFORELIFE. |
| `reexist.beforelife` (`BL-01`–`BL-08`) | **Developer B** | Dev B implements after P01 contracts & `tools.http` are locked. |
| `reexist.afterlife` | **Abhi (AFTERLIFE)** | Abhi owns independently. |
| `reexist.scoring` & `reexist.dossiers` | **Shared (Dev B lead)** | Dev B implements deterministic scoring, confidence, and dossier renderers (P06). |
| `reexist.memory` & `reexist.cli` | **Abhi (AFTERLIFE)** | Abhi owns SQLite persistence & CLI. |

---

## 9. Exact Implementation Order

1. **Step 0 (Blocker Resolution):** Abhi pushes his `intelligence/github/` branch to `origin` so both developers can verify the 101 tests, inspect `transport.py`/`models.py`/`provenance.py`, and finalize the `tools.http` protocol.
2. **Step 1 (P01 Cleanup & Contracts PR):** Apply approved baseline CI fixes (`src/reexist/dossiers/__init__.py`, `investigation.py:116`, Ruff `isort`, `.gitattributes` LF) and lock the shared `reexist.models` extensions.
3. **Step 2 (P01/P02 Shared HTTP + Budget):** Implement `reexist.tools.http` (`AsyncHttpClient`, `RequestBudgetTracker`, `RateLimiter`, `RetryPolicy`, security policy) with `httpx` added to `pyproject.toml`. Abhi migrates `intelligence/github/transport.py`.
4. **Step 3 (P02 BEFORELIFE Research Adapters):** Add `trafilatura>=1.8.0` and `ddgs`; implement HN Algolia, Stack Exchange v2.3, Discourse, Web search/extractor, and `reexist.evidence` deduplication with mocked tests.
5. **Step 4 (P03-A):** Implement `BL-01`–`BL-08` in `reexist.beforelife`.
6. **Step 5 (P04 / P06 / P05):** Add `pydantic-ai` in P04, `scoring`/`dossiers` in P06, and Cross-Lifecycle Intelligence in P05.

---

## 10. Risks and Unresolved Questions

1. **Integration Blocker — Missing `intelligence/github/` in Repo:** Abhi's GitHub intelligence code and 101 tests are not on `origin`. Transport migration and GitHub/PyPI interface signatures cannot be verified until pushed.
2. **Duplicate `provenance.py` / `errors.py` Risk:** Abhi's `intelligence/github/` reportedly includes `models.py`, `errors.py`, and `provenance.py`. We must inspect those files once pushed to ensure they map cleanly onto `reexist.models.EvidenceRecord` and `InvestigationError` without creating competing schemas.
3. **Contract Location (`beforelife.py` vs. `investigation.py`):** Confirm whether the new BEFORELIFE contracts live in `src/reexist/models/beforelife.py` (re-exported in `reexist.models.__init__`) to keep `investigation.py` concise.
