# RE:EXIST

> Before the first commit. Beyond the last.

RE:EXIST is a local-first, CLI-first software opportunity intelligence product built around a **single reasoning agent** and two investigation foundations:

- **BEFORELIFE**: Discover software worth creating (unmet problems, demand validation, existing alternatives, competitive gaps, and MVP scoping).
- **AFTERLIFE**: Discover software worth reviving (dormant open-source projects, dormancy classification, surviving demand, read-only technical archaeology, license eligibility, and recovery planning).

A shared cross-lifecycle intelligence layer compares creation, revival, modernization, and extension strategies using verifiable, source-traceable evidence.

## Current status

| Area | Status | Notes |
|---|---|---|
| Package layout (`src/reexist/`) | **Implemented** | 12 module boundaries established under `src` layout |
| Shared data contracts (`reexist.models`) | **Implemented (Provisional)** | Pydantic v2 models and enums; pending joint approval |
| Intelligence providers (`reexist.intelligence`) | **Implemented** | GitHub REST and issue search, PyPI, deps.dev, and OSV. Optional GitHub.com Discussions client verified with mocks. |
| AFTERLIFE engine (`reexist.afterlife`) | **Implemented (Standalone)** | Discovery, dormancy, history, demand, static archaeology, deps/licensing, recovery, pipeline, `AfterlifeToolset` |
| Local persistence (`reexist.memory`) | **Implemented** | SQLite investigation history, provenance, feedback, and caching for public deps.dev dependency graphs |
| CLI (`reexist.cli`) | **Implemented (AFTERLIFE & History)** | `reexist afterlife inspect/investigate/discover` and `reexist history list/show/evidence/export/delete` |
| Engineering tooling & CI | **Implemented** | `uv`, Hatchling, Ruff, mypy (`strict`), pytest, GitHub Actions |
| BEFORELIFE, shared agent, scoring, dossiers | **Separate integration** | End-to-end shared product verification is pending. |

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

Export the environment overrides your workflow needs. `.env.example` lists example values. Keep credentials out of Git.

## Standalone AFTERLIFE

```bash
uv run reexist afterlife discover "python developer tools" --language Python
uv run reexist afterlife inspect pallets/itsdangerous --max-requests 40 --max-duration 180
uv run reexist history list
uv run reexist history evidence <investigation-id> --json
```

`investigate` is an alias for the same workflow. Discovery currently takes a topic argument even when language is supplied. Saved investigations use `REEXIST_DB_PATH` or `./data/reexist.sqlite3`. Pass `--no-save` to skip SQLite use, `--no-cache` to bypass the research cache, or repeat `--disable-provider` with `pypi`, `osv` or `depsdev` to control ecosystem lookups.

The investigation can run with anonymous GitHub REST access. Evidence and partial results remain usable when a request limit, provider error, or cancellation interrupts the workflow. The CLI exposes provider outcomes in human-readable progress. The default CLI activates GitHub, PyPI, OSV and deps.dev where relevant. [Integration handoff](docs/integration/AFTERLIFE_A15_HANDOFF.md) · [Evaluation](docs/evaluation/AFTERLIFE_A15_EVALUATION.md)

## Architecture & Module Ownership

RE:EXIST uses one repository, one product, and one reasoning agent. `BEFORELIFE` and `AFTERLIFE` are investigation modules, not separate autonomous agents.

| Module | Ownership | Responsibility | Status |
|---|---|---|---|
| `reexist.afterlife` | Abhi | Repository discovery, dormancy classification, recovery planning | Standalone workflows implemented |
| `reexist.beforelife` | Developer B | Problem discovery, clustering, demand validation, MVP definition | Separate integration |
| `reexist.intelligence` | Abhi | Read-only GitHub, PyPI, deps.dev and OSV adapters | Implemented |
| `reexist.memory` | Abhi | Local SQLite persistence for investigations, evidence, and feedback | Implemented |
| `reexist.cli` | Abhi | `reexist` CLI commands and progress reporting | AFTERLIFE and history implemented |
| `reexist.agent` | Shared (Dev B lead) | Single-agent orchestration and budget enforcement | Stub |
| `reexist.scoring` | Shared (Dev B lead) | Rubric scoring, eligibility gates, and confidence evaluation | Stub |
| `reexist.dossiers` | Shared (Dev B lead) | Terminal, Markdown, and sanitized JSON dossier generation | Stub |
| `reexist.models` | Shared | Provider-independent Pydantic v2 contracts | Implemented (Provisional) |
| `reexist.tools` | Shared | Deterministic tooling, bounded HTTP and request accounting | Shared transport and request tracker implemented |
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

