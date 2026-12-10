# BEFORELIFE Technical Decisions & Feasibility (P00)

**Phase:** P00 — Research and Technical Feasibility
**Date:** 2026-12-09
**Purpose:** Evaluate the proposed technology stack and explicitly separate **Verified Decisions** (confirmed by repository inspection and official docs) from **Proposed Decisions** (awaiting joint approval before P01/P02 implementation).

---

## 1. Stack Feasibility Evaluation

| Technology | Role | Evaluation & Evidence | Status |
|---|---|---|---|
| **Python 3.12+** | Core language | Configured in `pyproject.toml` (`requires-python = ">=3.12"`), active in `.venv` (3.12.13) and CI. | **Verified** |
| **Pydantic v2 (`>=2.10`)** | Shared contracts & validation | Installed (`2.14.4` in `.venv`), `pydantic.mypy` plugin enabled and passing `mypy --strict`. | **Verified** |
| **uv + Hatchling** | Packaging & env management | `uv.lock` and `pyproject.toml` build backend configured and active. | **Verified** |
| **pytest / Ruff / mypy** | Quality & test gates | Configured in `pyproject.toml` and `.github/workflows/ci.yml` (`strict=true`, line-length 100). Baseline fixes needed for CRLF/isort/`dossiers`. | **Verified** |
| **GitHub Actions** | CI pipeline | `.github/workflows/ci.yml` runs `ruff check`, `ruff format --check`, `mypy src`, `pytest`, `uv build`. | **Verified** |
| **HTTPX (`httpx`)** | Async/sync HTTP client | Supports `AsyncClient`, HTTP/2, strict timeouts, and transport-level retries (`httpx-retries` or custom transport). Zero-cost MIT/BSD. | **Proposed (P02)** |
| **Trafilatura** | Web content extraction | Apache-2.0 licensed since v1.8.0 (previously GPLv3+); extracts clean main text and metadata from raw HTML fetched via HTTPX. | **Proposed (P02)** |
| **PydanticAI** | Single-agent orchestration | Native Pydantic v2 structured `output_type`, `@agent.tool` contracts, and first-class Ollama/Groq/Gemini model abstraction. | **Proposed (P04)** |
| **SQLite (`sqlite3`)** | Persistent memory | Built into Python stdlib; zero external DB server; owned by Abhi (`reexist.memory`), integrated via repository/store interfaces. | **Proposed (P02/P07)** |
| **DuckDuckGo (`ddgs`)** | Zero-key web search | Zero-config fallback for `BL-04`/`BL-06` web discovery; paired behind a `SearchProvider` protocol so Tavily/SearXNG can swap in. | **Proposed (P02)** |

---

## 2. Verified Decisions (Already Locked in Repo Foundation)

1. **Python 3.12+ with strict `mypy` + `pydantic.mypy` + `Ruff` (100 chars)** is the enforced code quality baseline.
2. **Modular Monolith (`src/reexist/`)**: One repository, one agent, one database, two investigation modules (`beforelife/` and `afterlife/`).
3. **Pure Pydantic v2 contracts (`reexist.models`)** with `extra="forbid"`, `AwareDatetime`, and `ClaimEpistemicStatus` / `FeasibilityStatus.UNKNOWN` separation.
4. **Zero mandatory paid infrastructure**: `InvestigationBudget.allow_paid_providers = False` by default.

---

## 3. Proposed Decisions (Require Joint / Human Review Before P01–P02)

1. **Hybrid Discovery Architecture**: Use structured APIs (HN Algolia, Stack Exchange v2.3, GitHub Issues/Discussions, Discourse) as **primary** discovery sources, and web search (DuckDuckGo default / optional Tavily or SearXNG) + `httpx` + `trafilatura` as **complementary** discovery/verification for `BL-04` and `BL-06`.
2. **Defer Reddit Integration**: Exclude Reddit from the MVP critical path due to closed self-service API registration.
3. **Add `httpx` and `trafilatura` (and optionally `ddgs`) in P02**, and **`pydantic-ai` in P04**, keeping `reexist.models` dependency-free (Pydantic only).
4. **Shared HTTP & GitHub Boundary**: Clarify whether `reexist.tools` provides the shared `httpx` rate-limited client used by both `beforelife` and `intelligence`, and whether `beforelife` calls `intelligence` for GitHub/PyPI lookups.
5. **Fix Baseline CI Issues**: Add missing `src/reexist/dossiers/__init__.py`, configure `[tool.ruff.lint.isort] known-first-party = ["reexist", "tests"]`, and fix `investigation.py:116` line length + LF line endings (`.gitattributes` or `ruff format`).
6. **Shared Contract Extensions in `reexist.models`**: Approve adding BEFORELIFE-specific models (`SourceMetadata`, `ProblemStatement`, `ProblemCluster`, `DemandAssessment`, `CompetitorAssessment`, `MVPPlan`, `ConfidenceAssessment`, `ScoreBreakdown`) in P01.
