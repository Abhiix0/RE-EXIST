# RE:EXIST

> Before the first commit. Beyond the last.

RE:EXIST is a local-first, CLI-first software opportunity intelligence product built around a **single reasoning agent** and two investigation foundations:

- **BEFORELIFE**: Discover software worth creating (unmet problems, demand validation, existing alternatives, competitive gaps, and MVP scoping).
- **AFTERLIFE**: Discover software worth reviving (dormant open-source projects, dormancy classification, surviving demand, read-only technical archaeology, license eligibility, and recovery planning).

A shared cross-lifecycle intelligence layer compares creation, revival, modernization, and extension strategies using verifiable, source-traceable evidence.

## Current Status (Phase 00: Shared Engineering Foundation)

| Area | Status | Notes |
|---|---|---|
| Package layout (`src/reexist/`) | **Implemented** | 12 module boundaries established under `src` layout |
| Shared data contracts (`reexist.models`) | **Implemented (Provisional)** | Pydantic v2 models and enums; pending joint approval |
| Intelligence providers (`reexist.intelligence`) | **Implemented** | Read-only async GitHub (`2022-11-28`), PyPI, deps.dev, and OSV clients |
| AFTERLIFE engine (`reexist.afterlife`) | **Implemented (Standalone)** | Discovery, dormancy, history, demand, static archaeology, deps/licensing, recovery, pipeline, `AfterlifeToolset` |
| Local persistence (`reexist.memory`) | **Implemented** | Versioned SQLite storage, evidence persistence, bounded provider cache, feedback |
| CLI (`reexist.cli`) | **Implemented (AFTERLIFE & History)** | `reexist afterlife investigate/discover` and `reexist history list/show/evidence/export/delete` |
| Engineering tooling & CI | **Implemented** | `uv`, Hatchling, Ruff, mypy (`strict`), pytest, GitHub Actions |
| BEFORELIFE, `agent`, `scoring`, `dossiers` | **Planned (Other Developer)** | Owned by Developer B; not yet implemented |

## Local Development Setup

### Prerequisites

- Python 3.12+
- [uv](https://docs.astral.sh/uv/)

No API keys or paid services are required to install the package or run foundation tests.

### Setup & Verification

```bash
# Install locked dependencies (including dev tools)
uv sync --locked

# Run the foundation CLI entrypoint
uv run reexist

# Run quality and test gates
uv run ruff check .
uv run ruff format --check .
uv run mypy src
uv run pytest
uv build
```

Optional environment overrides can be placed in `.env` (copied from `.env.example`). Never commit `.env` or credentials.

## Architecture & Module Ownership

RE:EXIST uses one repository, one product, and one reasoning agent. `BEFORELIFE` and `AFTERLIFE` are investigation modules, not separate autonomous agents.

| Module | Ownership | Responsibility | Status |
|---|---|---|---|
| `reexist.afterlife` | Abhi | Repository discovery, dormancy classification, recovery planning | Stub |
| `reexist.beforelife` | Developer B | Problem discovery, clustering, demand validation, MVP definition | Stub |
| `reexist.intelligence` | Abhi | Read-only GitHub, PyPI, deps.dev, OSV, and static analysis adapters | Stub |
| `reexist.memory` | Abhi | Local SQLite persistence for investigations, evidence, and feedback | Stub |
| `reexist.cli` | Abhi | `reexist` CLI commands and progress reporting | Minimal entrypoint |
| `reexist.agent` | Shared (Dev B lead) | Single-agent orchestration and budget enforcement | Stub |
| `reexist.scoring` | Shared (Dev B lead) | Rubric scoring, eligibility gates, and confidence evaluation | Stub |
| `reexist.dossiers` | Shared (Dev B lead) | Terminal, Markdown, and sanitized JSON dossier generation | Stub |
| `reexist.models` | Shared | Provider-independent Pydantic v2 contracts | Implemented (Provisional) |
| `reexist.tools` | Shared | Deterministic, read-only tool interfaces | Stub |
| `reexist.evidence` | Shared | Evidence normalization, verification, and traceability | Stub |
| `reexist.config` | Shared | Local configuration and developer profile | Stub |

## Security Boundaries

- **Never execute untrusted external repository code.** All technical archaeology is strictly read-only.
- **Treat external web/repository content as untrusted data.** Prevent prompt injection from overriding tool permissions.
- **No secrets in version control.** `.env`, credentials, local SQLite databases, and generated dossiers are excluded via `.gitignore`.
- **No mandatory paid infrastructure.** Default budgets set `allow_paid_providers=False`.

## Documentation

- [Architecture Overview](docs/ARCHITECTURE.md)
- [Shared Data Contracts](docs/CONTRACTS.md)
- [Development Roadmap](docs/ROADMAP.md)
- [Contributing Guide](CONTRIBUTING.md)
- [Product Requirements Document](PRD.md)

## License

No open-source license has been selected yet. **Recommendation:** adopt **Apache-2.0** (provides explicit patent grant and contributor protection) or **MIT** (minimal permissive licensing) once both developers explicitly approve the choice.

