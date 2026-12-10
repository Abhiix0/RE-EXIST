# BEFORELIFE Implementation Plan (P01 Proposal)

**Phase:** P01 — Architecture and Shared Contracts
**Status:** Proposed for Joint Review — **Do not begin P02 until P01 is approved.**

---

## 1. Proposed Repository Structure (BEFORELIFE & Shared Extensions)

```text
src/reexist/
├── models/                     # Shared (Joint approval before edits)
│   ├── enums.py                # + ProblemSeverity, SolutionType, ScoreDimension
│   ├── evidence.py             # + SourceMetadata, optional metadata/is_contradictory
│   ├── investigation.py        # + AlternativeSolution/Feasibility extensions, InvestigationResult fields
│   └── beforelife.py           # Proposed new module: ProblemStatement..MVPPlan, ScoreBreakdown, etc.
├── tools/                      # Shared HTTP & research primitives (P02)
│   ├── http.py                 # AsyncHttpClient, RateLimiter, RetryPolicy, SSRF/URL guard
│   ├── protocols.py            # SourceAdapter, SearchProvider, WebExtractor protocols
│   ├── hackernews.py           # HN Algolia + Firebase adapter
│   ├── stackexchange.py        # Stack Exchange v2.3 adapter (with backoff compliance)
│   ├── discourse.py            # Configurable Discourse forum adapter
│   ├── search.py               # DuckDuckGo (ddgs) default + optional Tavily/SearXNG
│   └── web_extractor.py        # Trafilatura HTML-to-text & metadata extractor
├── evidence/                   # Shared provenance & deduplication (P02)
│   ├── hashing.py              # URL canonicalization & SHA-256 content hashing
│   └── manager.py              # EvidenceRecord builder, deduplicator, secret redactor
├── beforelife/                 # Developer B owned (P03-A)
│   ├── discovery.py            # BL-01: Problem discovery
│   ├── normalization.py        # BL-01/02: Text sanitization & normalization
│   ├── clustering.py           # BL-02: Semantic clustering & deduplication
│   ├── demand.py               # BL-03: Demand validation
│   ├── solutions.py            # BL-04: Existing solution discovery
│   ├── competitors.py          # BL-05: Competitor & gap analysis
│   ├── adversarial.py          # BL-06: Adversarial validation
│   ├── feasibility.py          # BL-07: Technical feasibility
│   ├── mvp_planner.py          # BL-08: MVP planning
│   └── pipeline.py             # Composable stage runner with partial-result preservation
├── agent/                      # Developer B lead (P04)
│   ├── providers.py            # ModelFactory (Ollama, Groq, Gemini, OpenAI-compat)
│   ├── budgets.py              # Request/token/duration/iteration guardrails
│   └── orchestrator.py         # PydanticAI single-agent orchestrator
├── scoring/                    # Developer B lead (P06)
│   ├── rubric.py               # Deterministic 6-dimension 0–100 scorer
│   ├── confidence.py           # Separate ConfidenceAssessment calculator
│   └── verdicts.py             # UnifiedVerdict resolver (9 verdicts)
└── dossiers/                   # Missing dir! Developer B lead (P01 stub, P06 implementation)
    ├── __init__.py             # Fixes failing test_imports.py
    ├── markdown.py             # Markdown dossier renderer
    ├── json_export.py          # Sanitized JSON dossier exporter
    └── terminal.py             # Concise terminal summary formatter
```

---

## 2. Dependency Decisions (Not Yet Installed)

| Package | Verified Latest Version | License | Python 3.12 Compat | Maintenance Status | Target Phase |
|---|---|---|---|---|---|
| `httpx` | `0.29.0` | BSD-3-Clause | Yes (`>=3.9`) | Active, industry standard | **P02** |
| `trafilatura` | `2.4.0` (pin `>=1.8.0`) | Apache-2.0 *(>=1.8.0)* | Yes (`3.10–3.12+`) | Active | **P02** |
| `ddgs` | `8.1.1` | MIT | Yes (`>=3.9`) | Active *(successor to `duckduckgo-search`)* | **P02** |
| `pydantic-ai` | `1.107.12` | MIT | Yes (`>=3.11`) | Active, Pydantic-native | **P04** |

- All 4 dependencies use permissive open-source licenses (BSD-3-Clause, Apache-2.0, MIT) compatible with both MIT and Apache-2.0 project licensing.
- `reexist.models` remains **pure Pydantic v2** with zero dependency on `httpx`, `trafilatura`, `ddgs`, or `pydantic-ai`.
- **Optional extras** (not required for core install): `tavily` / `openai` can remain optional or use `httpx` directly to avoid dependency bloat.

---

## 3. Minimal Baseline CI Cleanup Proposal (Requires Approval)

P00 revealed pre-existing baseline failures on `main` (`9f7dcb8`). Below is a minimal cleanup plan separating **functional fixes** from **formatting-only changes**:

### A. Functional Fixes (Required for `pytest` and `ruff check` to pass)
1. **Create `src/reexist/dossiers/__init__.py`**: Minimal package docstring + `__all__ = []` so `tests/unit/test_imports.py::test_package_modules_import_cleanly[reexist.dossiers]` passes (currently 1 failure out of 28 tests).
2. **Fix `src/reexist/models/investigation.py:116`**: Wrap line 116 (`investigation_id: str = Field(...)`) to `<= 100` chars to resolve Ruff `E501`.
3. **Configure `[tool.ruff.lint.isort]` in `pyproject.toml` (or sort imports)**: Add `known-first-party = ["reexist", "tests"]` (or run `ruff check --fix` on the 3 test files) to resolve the 3 `I001` import-sorting errors in `tests/conftest.py`, `tests/integration/test_cross_foundation_compatibility.py`, and `tests/unit/test_contracts.py`.
4. **Update `.github/workflows/ci.yml` / docs note (if needed)**: Ensure `pytest` runs via `uv run pytest` / `python -m pytest` so `.` is on `sys.path`.

### B. Formatting-Only Changes (Separate Commit Recommended)
- **21 files flagged by `ruff format --check .` on Windows**: Caused by Git converting LF to CRLF on Windows checkout (`autocrlf=true`).
- **Proposal:** Add a `.gitattributes` file (`* text=auto eol=lf` for `*.py`, `*.md`, `*.toml`, `*.yml`) and normalize line endings in one dedicated `chore(repo): normalize LF line endings` commit so `ruff format --check .` passes identically on Windows and Ubuntu CI.

*No baseline files have been modified yet pending developer + teammate approval.*

---

## 4. Phased Execution Roadmap

| Phase | Scope | Key Deliverables | Dependencies / Gates |
|---|---|---|---|
| **P01 (Current)** | Architecture & Shared Contracts | `docs/beforelife/` specs, joint contract review, CI cleanup approval | **Gate:** Approval from Developer B & Abhi |
| **P02** | Research Infrastructure | `reexist.tools` (`httpx`, throttling, retry, HN, SE, Discourse, `ddgs`, `trafilatura`), `reexist.evidence`, mocked fixtures | **Gate:** Shared `tools.http` & `intelligence` boundary agreed |
| **P03-A** | BEFORELIFE Core (`BL-01`–`BL-08`) | `discovery`, `normalization`, `clustering`, `demand`, `solutions`, `competitors`, `adversarial`, `feasibility`, `mvp_planner`, `pipeline` | Parallel with Abhi's `P03-B` (`AFTERLIFE`) |
| **P04** | Agent Orchestration | `reexist.agent` (`pydantic-ai`, Ollama/Groq switching, budget & loop limits) | Uses `P03-A` (and `P03-B` when ready) |
| **P06** | Scoring, Confidence & Dossiers | `reexist.scoring` (deterministic rubric) + `reexist.dossiers` (MD/JSON/terminal) | Can develop alongside P04 |
| **P05** | Cross-Lifecycle Intelligence | `EXPLORE` & `COMPARE` modes reconciling BEFORELIFE + AFTERLIFE | **Gate:** Abhi's `P03-B` contracts stable |
| **P08** | Security & Evaluation | Prompt-injection tests, secret-redaction tests, curated benchmark in `tests/evaluation/` | Final quality gate before release |
