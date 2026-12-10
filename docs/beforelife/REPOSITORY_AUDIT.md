# BEFORELIFE Repository Audit & Specification Analysis (Phase 0)

**Branch:** `feature/beforelife` (branched from `main` at `9f7dcb8`)
**Audit Date:** 2026-12-09
**Auditor:** BEFORELIFE Engineering

---

## 1. Current Repository Structure

The repository is **not empty**. Commit `9f7dcb8 ("feat: Base foundation")` established a Phase 00 shared engineering foundation with a `src/` package layout, provisional Pydantic v2 contracts, tooling configuration, CI, and test suites:

```text
RE-EXIST/
├── .github/workflows/ci.yml        # GitHub Actions CI: uv, ruff check/format, mypy, pytest, uv build
├── .env.example                    # Local config template (Ollama, Groq, GitHub, SQLite, budgets)
├── .gitignore
├── CONTRIBUTING.md                 # Team ownership boundaries, Git workflow, quality standards
├── PRD.md                          # Primary product specification (393 lines)
├── README.md                       # Foundation status, setup, module ownership table
├── pyproject.toml                  # Python >=3.12, pydantic>=2.10, dev deps (ruff, mypy, pytest)
├── uv.lock                         # Locked dependency graph
├── docs/
│   ├── ARCHITECTURE.md             # High-level single-agent flow & security boundaries
│   ├── CONTRACTS.md                # Provisional reexist.models documentation & examples
│   └── ROADMAP.md                  # Phase status overview (Phase 00 -> P09)
├── src/reexist/
│   ├── __init__.py                 # __version__ = "0.1.0"
│   ├── afterlife/__init__.py       # Stub (Abhi)
│   ├── agent/__init__.py           # Stub (Shared / Dev B lead)
│   ├── beforelife/__init__.py      # Stub (Developer B)
│   ├── cli/__init__.py             # Minimal entrypoint: `reexist` prints version (Abhi)
│   ├── config/__init__.py          # Stub (Shared)
│   ├── evidence/__init__.py        # Stub (Shared)
│   ├── intelligence/__init__.py    # Stub (Abhi)
│   ├── memory/__init__.py          # Stub (Abhi)
│   ├── models/                     # Implemented (Provisional)
│   │   ├── __init__.py
│   │   ├── enums.py                # 11 StrEnum definitions
│   │   ├── evidence.py             # ReexistBaseModel, EvidenceReference, EvidenceRecord, utc_now
│   │   └── investigation.py        # Request, Budget, Feasibility, Alternative, Risk, Error, Partial, Result
│   ├── scoring/__init__.py         # Stub (Shared / Dev B lead)
│   └── tools/__init__.py           # Stub (Shared)
└── tests/
    ├── conftest.py                 # Shared pytest fixtures
    ├── fixtures/
    │   ├── __init__.py
    │   └── contracts.py            # Factory helpers for contracts
    ├── integration/
    │   └── test_cross_foundation_compatibility.py
    ├── unit/
    │   ├── test_contracts.py
    │   └── test_imports.py         # Verifies all 12 module boundaries import cleanly
    └── evaluation/README.md        # Placeholder for evaluation benchmarks
```

---

## 2. Existing Implementation & Baseline Verification

### What Is Implemented
1. **Shared Data Contracts (`src/reexist/models/`)**:
   - `enums.py`: `InvestigationMode`, `InvestigationStatus`, `ConfidenceLevel`, `UnifiedVerdict`, `SourceType`, `ClaimEpistemicStatus`, `EvidenceReliability`, `FeasibilityStatus`, `MaintenanceStatus`, `RiskSeverity`, `ErrorSeverity`.
   - `evidence.py`: `ReexistBaseModel` (`extra="forbid"`, `str_strip_whitespace=True`), `utc_now()`, `EvidenceReference`, `EvidenceRecord`.
   - `investigation.py`: `InvestigationBudget`, `InvestigationRequest`, `FeasibilityAssessment`, `AlternativeSolution`, `Risk`, `InvestigationError`, `PartialResultInfo`, `InvestigationResult` (with state-consistency `@model_validator`).
2. **CLI Entrypoint (`src/reexist/cli/__init__.py`)**: Minimal `main()` printing `RE:EXIST v0.1.0 (foundation)`.
3. **Tooling & CI**: `uv`, `hatchling`, `ruff` (line-length 100), `mypy` (`strict = true` + `pydantic.mypy`), `pytest` (`unit`, `integration`, `evaluation` markers), and `.github/workflows/ci.yml`.

### Baseline Verification Results on `main` (`9f7dcb8`)
Running the documented CI checks locally against `main` revealed **three pre-existing baseline issues**:
1. **`pytest` (`python -m pytest`)**: **27 passed, 1 failed**.
   - `tests/unit/test_imports.py::test_package_modules_import_cleanly[reexist.dossiers]` fails with `ModuleNotFoundError: No module named 'reexist.dossiers'` because `src/reexist/dossiers/__init__.py` was omitted from `src/reexist/` even though `README.md`, `CONTRIBUTING.md`, `PRD.md`, and `tests/unit/test_imports.py` all list it.
   - Note: invoking `.venv\Scripts\pytest.exe` directly without `python -m pytest` also fails on `from tests.fixtures import ...` unless `.` is on `PYTHONPATH`.
2. **`ruff check .`**: **4 errors** on `main`:
   - `E501` line length (101 > 100) in `src/reexist/models/investigation.py:116`.
   - `I001` unsorted imports in `tests/conftest.py`, `tests/integration/test_cross_foundation_compatibility.py`, and `tests/unit/test_contracts.py` (due to `tests` not being configured as first-party in `[tool.ruff.lint.isort]` or import ordering).
3. **`ruff format --check .`**: **21 files would be reformatted** (primarily CRLF vs LF line endings on Windows checkout plus `investigation.py:116`).
4. **`mypy src`**: **Passed** (`Success: no issues found in 15 source files`).

---

## 3. Relevant PRD Requirements

### BEFORELIFE Core Requirements (`PRD.md` Section 8)
| ID | Requirement | Summary |
|---|---|---|
| `BL-01` | Problem discovery | Discover recurring technical frustrations, workflow limitations, and unmet needs from public sources. |
| `BL-02` | Problem clustering | Group related complaints, deduplicate reports, and avoid counting copied reports as independent evidence. |
| `BL-03` | Demand validation | Assess recurrence, independent reports, recency, severity, workarounds, and continued relevance. |
| `BL-04` | Solution discovery | Identify maintained, discontinued, and experimental direct/indirect alternatives. |
| `BL-05` | Gap analysis | Document limitations, missing capabilities, and adoption barriers. |
| `BL-06` | Adversarial validation | Actively search for reasons *not* to build (adequate alternatives, weak demand, complexity, costs, weak differentiation). |
| `BL-07` | Technical feasibility | Investigate technologies, APIs, dependencies, infrastructure, security, licensing, and constraints. |
| `BL-08` | MVP definition | Propose smallest useful product, non-goals, technologies, effort range, risks, and assumptions. |
| `BL-09` | Creation dossier | Produce structured, evidence-backed recommendation (terminal, Markdown, JSON). |

### Cross-Lifecycle & System Requirements (`PRD.md` Sections 10–19, 23–25)
- **Cross-lifecycle (`CL-01`–`CL-05`)**: Match validated problems to existing/dormant implementations and compare `BUILD` vs `REVIVE` vs `MODERNIZE` vs `EXTEND` vs `PASS`.
- **Scoring & Confidence (Sections 14–16)**: Deterministic 0–100 rubric (Demand 25%, Unmet Need 20%, Technical Feasibility 20%, Differentiation 15%, Effort Feasibility 10%, Long-Term Usefulness 10%) kept strictly separate from `ConfidenceLevel` (`HIGH`, `MODERATE`, `LOW`, `INSUFFICIENT`) and supporting all 9 `UnifiedVerdict` values.
- **Evidence Management (Section 18)**: Every major claim must trace to an `EvidenceRecord` with URL, source type, timestamps, extract, and `ClaimEpistemicStatus`.
- **Zero Mandatory Cost & Local-First (Sections 20, 24, 29)**: At least one supported end-to-end workflow must require ₹0 mandatory expenditure (`allow_paid_providers=False`).

---

## 4. Ownership Reconciliation (PRD vs. Latest Work Division)

The master directive establishes the latest developer-approved work division, which **supersedes older ownership text in `PRD.md` Section 27** and aligns with `CONTRIBUTING.md` / `README.md`:

| Area | PRD.md Sec 27 | Latest Approved Ownership | Modules |
|---|---|---|---|
| **BEFORELIFE Core** | Developer B | **Developer B (Our Scope)** | `reexist.beforelife` |
| **Web Research Integrations** | Shared | **Developer B (Our Scope)** | `reexist.tools` / `reexist.beforelife` adapters |
| **LLM Provider & Agent Orchestration** | Shared | **Developer B Lead** (Shared review) | `reexist.agent` |
| **Scoring & Confidence Engine** | Shared | **Developer B Lead** (Shared review) | `reexist.scoring` |
| **Dossier Generation** | Shared | **Developer B Lead** (Shared review) | `reexist.dossiers` (missing dir!) |
| **AFTERLIFE Core** | Abhi | **Abhi (Teammate)** | `reexist.afterlife` |
| **GitHub / PyPI / deps.dev / OSV / AST** | Shared | **Abhi (Teammate)** | `reexist.intelligence` |
| **SQLite Persistent Memory** | Shared | **Abhi (Teammate)** | `reexist.memory` |
| **CLI & Packaging/Release** | Shared | **Abhi (Teammate)** | `reexist.cli`, `pyproject.toml` release |
| **Shared Architecture & Contracts** | Shared | **Joint Ownership** | `reexist.models`, `reexist.evidence`, `reexist.config`, `reexist.tools` interfaces |

**Conflict Note:** `PRD.md` Section 27 lists "integrations, scoring, verdicts, CLI" under "Shared", whereas `README.md`, `CONTRIBUTING.md`, and the Master Directive clarify that **Abhi** owns `intelligence/` (GitHub, PyPI, deps.dev, OSV, static analysis), `memory/` (SQLite), and `cli/`, while **Developer B** owns `beforelife/`, web research integrations, LLM provider integration, and leads `agent/`, `scoring/`, and `dossiers/`. All changes to `reexist.models/` remain strictly joint.

---

## 5. Dependencies on AFTERLIFE & Shared Boundaries

1. **Shared Pydantic Contracts (`reexist.models`)**:
   - Currently `reexist.models` has high-level `InvestigationRequest` and `InvestigationResult`, but **lacks BEFORELIFE-specific domain contracts** needed for P01/P03-A: `SourceMetadata`, `ProblemStatement`, `ProblemCluster`, `DemandAssessment`, `ExistingSolution` (or extending `AlternativeSolution`), `CompetitorAssessment`, `OpportunityAssessment`, `MVPPlan`, `ConfidenceAssessment`, and `OpportunityVerdict` / scoring breakdown.
   - Any additions to `reexist.models` require teammate review before locking in P01.
2. **GitHub & PyPI Intelligence (`reexist.intelligence` — Abhi)**:
   - BEFORELIFE needs GitHub Issues/Discussions search and PyPI/repo discovery for `BL-01` (Problem Discovery) and `BL-04` (Existing Solution Discovery).
   - **Boundary decision needed:** Either `reexist.intelligence` exposes shared read-only GitHub/PyPI query interfaces that BEFORELIFE calls, or BEFORELIFE uses its own `tools/` HTTP adapters for public web/forum/GitHub issue search until `intelligence/` is ready, avoiding duplicated GitHub auth/rate-limit logic.
3. **SQLite Persistence (`reexist.memory` — Abhi)**:
   - BEFORELIFE must not build a separate database. `EvidenceRecord` and `InvestigationResult` caching/persistence will integrate with `reexist.memory` interfaces.
4. **Cross-Lifecycle Intelligence (`CL-01`–`CL-05`, Phase P05)**:
   - Cannot be finalized until both `BEFORELIFE` (`ProblemCluster`) and `AFTERLIFE` (`DormancyAssessment` / repo candidates) have stable contracts.

---

## 6. Missing Components

1. **`src/reexist/dossiers/__init__.py`**: Missing directory/module despite being referenced in `PRD.md`, `README.md`, `CONTRIBUTING.md`, and failing in `tests/unit/test_imports.py`.
2. **BEFORELIFE Research & Investigation Modules**: `beforelife/` is an empty stub; all 8 modules (`BL-01`–`BL-08`) are unimplemented.
3. **Research Infrastructure (`tools/`, `evidence/`, `config/`)**: HTTP client abstraction, rate limiting, retry/backoff, response normalization, evidence hashing/deduplication, and config loading are unimplemented.
4. **Agent & LLM Provider Abstraction (`agent/`)**: `pydantic-ai` and `httpx` are not yet installed in `pyproject.toml`.
5. **Scoring & Dossier Modules (`scoring/`, `dossiers/`)**: Deterministic rubric engine, confidence calculator, and Markdown/JSON dossier renderers are unimplemented.
6. **Evaluation Dataset (`tests/evaluation/`)**: Only a `README.md` placeholder exists; no curated positive/negative/ambiguous developer problem benchmark exists yet.

---

## 7. Architectural Risks

1. **Pre-existing CI Failure on `main`**: `reexist.dossiers` missing + Ruff formatting/linting errors will fail CI on PRs unless fixed cleanly in a coordinated foundation/P01 PR.
2. **Contract Drift Between Foundations**: If BEFORELIFE invents local models without aligning with `reexist.models`, P05 cross-lifecycle integration will break.
3. **Duplicated GitHub/HTTP Infrastructure**: Both `intelligence/` (Abhi) and `beforelife/` (Dev B) need HTTPX, throttling, and GitHub API access. A shared `tools/` HTTP & rate-limit layer prevents duplication.
4. **Free-Tier API Constraints**: Reddit API now requires manual approval and is closed to new self-service public requests; Groq's free tier has tight 6k–8k TPM limits that can reject large unchunked prompts.

---

## 8. Recommended Execution Order

1. **P00 (Current)**: Complete competitive, source API, LLM provider, and technical feasibility research (`docs/beforelife/*.md`). **Gate:** Human + teammate review of P00 and joint approval items.
2. **P01**: Finalize `docs/beforelife/ARCHITECTURE.md`, `DATA_CONTRACTS.md`, `IMPLEMENTATION_PLAN.md`, `ACCEPTANCE_CRITERIA.md`; propose shared contract additions to `reexist.models` and create `src/reexist/dossiers/__init__.py` (and fix baseline lint/test issues with approval).
3. **P02**: Implement reusable research infrastructure (`httpx` async client, throttling, retry/backoff, source adapters for GitHub/HN/StackExchange/Discourse/Web, normalization, evidence generation, fixtures).
4. **P03-A**: Implement `BL-01` through `BL-08` in `reexist.beforelife` with full unit/integration tests.
5. **P04**: Implement `reexist.agent` single-agent orchestration with PydanticAI, provider switching (Ollama/Groq), budgets, and iteration/timeout guards.
6. **P06**: Implement deterministic `reexist.scoring` and `reexist.dossiers` (Markdown + JSON).
7. **P05**: Coordinate with Abhi to implement Cross-Lifecycle Intelligence once AFTERLIFE (`P03-B`) contracts are ready.
8. **P08**: Security hardening, prompt-injection tests, and curated evaluation benchmark in `tests/evaluation/`.
