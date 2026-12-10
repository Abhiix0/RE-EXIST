<p align="center">
  <img src="assets/logo.svg" alt="RE:EXIST logo" width="280">
</p>

<h1 align="center">RE:EXIST</h1>

<p align="center">
  <strong>Before the first commit. Beyond the last.</strong><br>
  Discover what deserves to exist — and what deserves to exist again.
</p>

<p align="center">
  <a href="https://github.com/Yashabhi0/RE-EXIST/actions/workflows/ci.yml">
    <img src="https://github.com/Yashabhi0/RE-EXIST/actions/workflows/ci.yml/badge.svg" alt="CI">
  </a>
  <img src="https://img.shields.io/badge/python-3.12%2B-3776AB?logo=python&logoColor=white" alt="Python 3.12+">
  <img src="https://img.shields.io/badge/architecture-local--first%20%7C%20%E2%82%B90%20mandatory-1f2937" alt="Local-First">
</p>

RE:EXIST is an evidence-driven, local-first software opportunity intelligence system built around a single reasoning agent and two complementary investigation foundations.

---

## What Is RE:EXIST?

Developers frequently invest weeks into projects based on gut feel, surface-level trends, or incomplete research — overlooking existing tools, misjudging demand, or reinventing software that already exists in a recoverable state.

RE:EXIST addresses this by investigating two complementary engineering questions using verifiable, source-traceable evidence:

- **What unresolved problems genuinely deserve new software?**
- **Which abandoned or neglected open-source projects deserve another life?**

Instead of acting as a generic idea generator, RE:EXIST is designed to separate validated demand from noise, surface contradictory evidence, evaluate technical feasibility, and recommend whether to build, revive, modernize, extend, or pass.

---

## Two Investigation Foundations

RE:EXIST is **one product, one repository, and one reasoning agent** composed of two independent investigation modules:

| Foundation | Mission | Core Scope | Status |
|---|---|---|---|
| **BEFORELIFE** | Discover what deserves to exist | Problem discovery from public communities, cross-source clustering and deduplication, demand validation, alternative/gap analysis, adversarial validation, technical feasibility, and MVP scoping. | Architecture & contracts implemented; discovery adapters planned |
| **AFTERLIFE** | Recover what deserves to return | Dormant repository discovery, dormancy classification, historical & surviving-demand analysis, read-only technical archaeology, license eligibility, and recovery roadmaps. | Read-only GitHub client implemented; analyzers planned |

A shared cross-lifecycle layer (planned) compares creation against revival and extension strategies so teams do not build from scratch when a viable project can be recovered — and do not revive a repository when a clean redesign is more defensible.

---

## How RE:EXIST Works

```mermaid
flowchart LR
    A["InvestigationRequest<br/>(Mode & Budget)"] --> B["Reasoning Agent<br/>[Planned]"]
    B --> C["BEFORELIFE<br/>Problem & Gap Discovery<br/>[Planned]"]
    B --> D["AFTERLIFE<br/>Repo & Dormancy Analysis<br/>[GitHub Client Ready]"]
    C --> E["Shared Evidence &<br/>Budgeted HTTP Tools<br/>[HTTP + Budget Ready]"]
    D --> E
    E --> F["Cross-Lifecycle<br/>Comparison & Scoring<br/>[Planned]"]
    F --> G["Unified Verdict<br/>& Confidence<br/>[Contracts Ready]"]
    G --> H["Markdown / JSON<br/>Dossier & SQLite<br/>[Planned]"]
```

Every factual claim in `InvestigationResult` is modeled to trace back to an `EvidenceRecord` with source URL, retrieval/publication timestamps, relevant extract, reliability, and explicit epistemic status (`verified_observation`, `reasonable_inference`, `user_provided`, `unverified_assumption`, or `missing_information`). Unknowns are kept strictly distinct from negative findings.

---

## Verdict System

The shared contract (`UnifiedVerdict` in [`src/reexist/models/enums.py`](src/reexist/models/enums.py)) defines nine strategic outcomes across creation, revival, and rejection:

| Verdict | Meaning |
|---|---|
| `BUILD` | Evidence supports developing a new software solution. |
| `REVIVE` | Recover and resume maintenance of a dormant implementation. |
| `MODERNIZE` | Update the technical foundation of an existing implementation. |
| `REIMAGINE` | Retain the core concept but redesign the implementation. |
| `EXTEND` | Improve an actively maintained solution rather than starting over. |
| `PROTOTYPE` | Run a bounded experiment before committing full engineering effort. |
| `INVESTIGATE` | Gather additional evidence before making a recommendation. |
| `PRESERVE` | Retain existing software as-is without unnecessary changes. |
| `PASS` | Do not pursue under current evidence and constraints. |

---

## Architecture & Technology Stack

RE:EXIST follows a **modular monolith** architecture with zero mandatory paid infrastructure (`allow_paid_providers=False` by default).

| Layer | Technology | Status |
|---|---|---|
| **Language & Packaging** | Python 3.12+, `uv`, Hatchling | Implemented |
| **Shared Data Contracts** | Pydantic v2 (`extra="forbid"`, UTC `AwareDatetime`) | Implemented |
| **HTTP & Budget Infrastructure** | `httpx` (`SharedHttpTransport`, `RetryPolicy`, `RequestBudgetTracker`) | Implemented |
| **GitHub Intelligence** | Read-only async GitHub REST client (`reexist.intelligence.github`) | Implemented |
| **Web Discovery & Extraction** | Hacker News, Stack Exchange, Discourse, `ddgs`, `trafilatura` | Planned |
| **Package & Security Intel** | PyPI, `deps.dev`, OSV, Python AST / `tree-sitter` | Planned |
| **Agent & LLM Inference** | `pydantic-ai` with local Ollama or Groq | Planned |
| **Persistence & CLI** | SQLite (`sqlite3`), Typer, Rich | Planned (minimal `reexist` stub only) |
| **Quality & CI** | Ruff, `mypy` (`strict = true` + `pydantic.mypy`), `pytest`, GitHub Actions | Implemented |

---

## Project Structure

```text
RE-EXIST/
├── assets/                     # Project brand assets (logo.svg)
├── docs/                       # Architecture, contracts, GitHub client, HTTP/budget, and roadmap docs
│   └── beforelife/             # P00/P01 research, audits, and BEFORELIFE specifications
├── src/reexist/
│   ├── models/                 # Shared Pydantic v2 contracts & enums (implemented)
│   ├── tools/                  # Shared HTTPX transport, retry policy, & RequestBudgetTracker (implemented)
│   ├── intelligence/github/    # Read-only async GitHub REST client & provenance mapping (implemented)
│   ├── beforelife/             # Problem discovery, clustering, demand, gaps, MVP (stub)
│   ├── afterlife/              # Dormancy classification & recovery planning (stub)
│   ├── agent/                  # Single-agent orchestration & model factory (stub)
│   ├── scoring/                # Deterministic rubric scoring & confidence (stub)
│   ├── dossiers/               # Terminal, Markdown, and JSON dossier renderers (stub)
│   ├── evidence/               # Evidence hashing & deduplication (stub)
│   ├── memory/                 # Local SQLite persistence (stub)
│   ├── config/                 # Local configuration & developer profile (stub)
│   └── cli/                    # `reexist` CLI executable (foundation stub)
├── tests/
│   ├── unit/                   # Isolated unit tests (contracts, GitHub client, HTTP transport, budget)
│   ├── integration/            # Cross-foundation contract & shared budget integration tests
│   ├── evaluation/             # Curated benchmark evaluations (placeholder)
│   └── fixtures/               # Deterministic contract builders
├── pyproject.toml              # Project metadata, Ruff, mypy, and pytest configuration
└── PRD.md                      # Primary product specification
```

---

## Current Development Status

RE:EXIST is in **active pre-release foundation development**. It does not yet provide a complete end-to-end CLI investigation workflow.

- [x] **Shared Engineering Foundation** — `src/` layout, `uv` lockfile, strict `mypy`, Ruff, `pytest`, and GitHub Actions CI.
- [x] **Shared Investigation Contracts (`reexist.models`)** — Typed Pydantic v2 models for requests, evidence, BEFORELIFE assessments, scoring breakdowns, confidence, and unified verdicts.
- [x] **Shared HTTP Transport & Request Budget (`reexist.tools`)** — Async `SharedHttpTransport` with concurrency limits, retry/backoff, size bounds, secret redaction, and investigation-wide `RequestBudgetTracker`.
- [x] **Read-Only GitHub Intelligence (`reexist.intelligence.github`)** — Async GitHub REST client, rate-limit handling, and provenance mapping (`EvidenceRecord`, `PartialResultInfo`).
- [ ] **GitHub Shared-Budget Migration & Ecosystem Adapters** — Migrating `GitHubTransport` onto the shared tracker; adding HN, Stack Exchange, Discourse, web, PyPI, `deps.dev`, and OSV adapters.
- [ ] **BEFORELIFE & AFTERLIFE Analyzers** — Problem clustering, demand validation, adversarial checks, dormancy classification, and technical archaeology.
- [ ] **Agent, Scoring, Dossiers, SQLite Memory & Full CLI** — `pydantic-ai` orchestration, deterministic rubric engine, dossier exports, persistence, and `reexist` subcommands.

---

## Getting Started

### Prerequisites

- **Python 3.12+**
- **[uv](https://docs.astral.sh/uv/)**

No API keys or paid services are required to install the package or run the offline test suite.

### Installation & Local Setup

```bash
# Clone the repository
git clone https://github.com/Yashabhi0/RE-EXIST.git
cd RE-EXIST

# Install locked dependencies (including dev tooling)
uv sync --locked

# Optional: copy local environment template (never commit .env)
cp .env.example .env

# Run the current foundation CLI stub
uv run reexist
```

Currently, `uv run reexist` prints the foundation version (`RE:EXIST v0.1.0 (foundation)`). Full investigation subcommands are scheduled for later phases.

---

## Testing & Quality

All mandatory tests run offline using deterministic fixtures and `httpx.MockTransport` (optional live GitHub smoke tests are skipped unless `REEXIST_RUN_LIVE_GITHUB_TESTS=1` is set).

```bash
# Run the test suite
uv run pytest

# Run Ruff linter and format verification
uv run ruff check .
uv run ruff format --check .

# Run strict static type checking
uv run mypy src

# Build distribution artifacts
uv build
```

---

## Roadmap

| Milestone | Scope | Status |
|---|---|---|
| **Phase 00** | Engineering foundation, tooling, CI, provisional contracts | Completed |
| **P00–P01** | Research feasibility, shared contracts, shared HTTP transport & request budget | Completed (GitHub transport migration pending) |
| **P02** | Research adapters (HN, Stack Exchange, Discourse, web, PyPI, `deps.dev`, OSV) & evidence manager | Planned |
| **P03-A / P03-B** | BEFORELIFE and AFTERLIFE investigation engines | Planned |
| **P04–P06** | `pydantic-ai` orchestration, cross-lifecycle intelligence, deterministic scoring & dossiers | Planned |
| **P07–P09** | Full `reexist` CLI, SQLite memory, security hardening, evaluation suite, and release | Planned |

For detailed specifications, see [PRD.md](PRD.md), [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), [docs/CONTRACTS.md](docs/CONTRACTS.md), [docs/GITHUB_INTELLIGENCE.md](docs/GITHUB_INTELLIGENCE.md), [docs/SHARED_HTTP_INFRASTRUCTURE.md](docs/SHARED_HTTP_INFRASTRUCTURE.md), and [docs/ROADMAP.md](docs/ROADMAP.md).

---

## Contributing

Contributions are welcome as the foundation modules stabilize. See [CONTRIBUTING.md](CONTRIBUTING.md) for ownership boundaries and conventions:

1. Branch from an up-to-date base branch using descriptive prefixes (`feat/...`, `fix/...`, `docs/...`).
2. Keep changes focused and use Conventional Commits.
3. Ensure `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy src`, and `uv run pytest` pass before opening a pull request.
4. Never commit `.env`, API keys, local SQLite databases, or generated dossiers.

---

## License

No open-source license has been selected yet (`LICENSE` is not present in the repository). Licensing will be finalized by the maintainers prior to initial public release.
