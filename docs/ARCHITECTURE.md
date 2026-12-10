# RE:EXIST Architecture

## Core Architectural Principles

1. **One Repository, One Product, One Reasoning Agent**: `BEFORELIFE` and `AFTERLIFE` are specialized investigation modules invoked by a single reasoning agent, not separate autonomous agents.
2. **Local-First & Zero Mandatory Cost**: Configuration, research caches, investigation memory, and dossiers live locally. Supported workflows must operate without mandatory paid services (`allow_paid_providers=False` by default).
3. **Provider Independence**: Shared contracts (`reexist.models`) do not depend on any LLM vendor, agent framework, or HTTP client.
4. **Read-Only Research & Untrusted Content Isolation**: External repositories and web pages are treated as untrusted data. External code is never executed.
5. **Preservation of Partial Findings**: Budget exhaustion or external tool failures must record structured `InvestigationError` entries and preserve valid partial evidence rather than discarding work.

## High-Level Flow

```text
Developer Objective (InvestigationRequest)
   │
   ▼
Single Reasoning Agent (reexist.agent)  [Planned: P04]
   ├──► BEFORELIFE (reexist.beforelife) [Planned: P03-A]
   │      Problem discovery, clustering, demand validation, alternatives, MVP
   └──► AFTERLIFE (reexist.afterlife)   [Planned: P03-B]
          Repo discovery, dormancy classification, archaeology, license, recovery
   │
   ▼
Evidence & Cross-Lifecycle Comparison   [Planned: P02 / P05]
   │
   ▼
Scoring, Confidence & Unified Verdict   [Planned: P06]
   │
   ▼
InvestigationResult ──► Dossiers (reexist.dossiers) & SQLite Memory (reexist.memory)
```

## Implemented vs. Planned Components

### Implemented

- `src/reexist/models/`: Provisional Pydantic v2 contracts (`InvestigationRequest`, `InvestigationBudget`, `EvidenceRecord`, `EvidenceReference`, `FeasibilityAssessment`, `AlternativeSolution`, `Risk`, `InvestigationError`, `PartialResultInfo`, `InvestigationResult`, and supporting enums).
- `src/reexist/intelligence/`: Read-only asynchronous clients for GitHub REST API (`2022-11-28`), PyPI JSON API, deps.dev v3, and OSV v1. See [GITHUB_INTELLIGENCE.md](GITHUB_INTELLIGENCE.md).
- `src/reexist/afterlife/`: Complete standalone AFTERLIFE investigation engine (`discovery`, `dormancy`, `history`, `demand`, `archaeology`, `dependencies`, `licensing`, `recovery`, `investigation` pipeline, and `AfterlifeToolset`).
- `src/reexist/memory/`: Versioned local SQLite persistence (`investigations`, `evidence_records`, `provider_cache`, `feedback`).
- `src/reexist/cli/`: `reexist` CLI (`afterlife investigate`, `afterlife discover`, `history list/show/evidence/export/delete`).
- Tooling & CI: `pyproject.toml`, `uv.lock`, Ruff, strict mypy, pytest, and GitHub Actions.

### Planned (Not Yet Implemented)

Proposed runtime dependencies (documented in `pyproject.toml`, not yet installed):

- **Agent orchestration**: `pydantic-ai` with local Ollama or Groq inference.
- **Web extraction**: `trafilatura`.
- **Additional Ecosystem intelligence**: PyPI, deps.dev, OSV, Python `ast`, `tree-sitter`.
- **Persistence**: Local SQLite (`sqlite3`).
- **CLI & Rendering**: `typer`, `rich`.

## Security Boundaries

- **Credential hygiene**: Secrets are loaded at runtime from environment variables or local `.env` (gitignored) and must be redacted from logs, errors, and exported dossiers.
- **No automatic external actions**: RE:EXIST never forks repositories, opens issues, submits PRs, or modifies external codebases.
- **Bounded execution**: Every investigation enforces `InvestigationBudget` limits on duration, external requests, tokens, and candidate counts.

