# Contributing to RE:EXIST

RE:EXIST is developed concurrently by two engineers sharing one codebase, one reasoning agent, and one set of typed contracts.

## Team Ownership Boundaries

- **Abhi (Developer A)**: `afterlife/`, `intelligence/`, `memory/`, `cli/`, and release engineering.
- **Developer B**: `beforelife/`, `agent/` orchestration, `scoring/`, `dossiers/`, and web research integrations.
- **Shared**: `models/`, `tools/`, `evidence/`, `config/`, architecture, CI, and documentation.

Changes to `src/reexist/models/` affect both foundations and require joint review before locking.

## Git Workflow

1. Branch from an up-to-date `main` branch using descriptive prefixes:
   - `feat/afterlife-...` or `feat/beforelife-...`
   - `fix/...`, `docs/...`, `chore/...`, `test/...`
2. Keep commits focused and use Conventional Commits (e.g., `feat(models): ...`, `chore(core): ...`).
3. Do not commit `.env`, API keys, SQLite databases, or generated dossiers.
4. Ensure all verification checks pass locally before opening a pull request:

```bash
uv sync --locked
uv run ruff check .
uv run ruff format --check .
uv run mypy src
uv run pytest
uv build
```

## Testing Conventions

Tests are organized into three suites under `tests/`:

- `tests/unit/`: Fast, isolated tests with no network or filesystem side effects.
- `tests/integration/`: Tests verifying module boundaries, contract round-trips, and fixture-backed workflows.
- `tests/evaluation/`: Benchmark and decision-quality evaluations (positive, negative, and ambiguous cases).

Use pytest markers (`@pytest.mark.unit`, `@pytest.mark.integration`, `@pytest.mark.evaluation`) where appropriate. Foundation and CI tests must never require external API keys or live network access.

Model integration tests run the configured SDKs against a mock HTTP transport.
See the [runtime review](docs/integration/INVESTIGATION_RUNTIME.md) for budgets
and persistence, and the [intelligence evaluation](docs/evaluation/FINAL_INTELLIGENCE_EVALUATION.md)
for deterministic fixtures and optional provider checks.

## Code Quality Standards

- Python 3.12+ with strict `mypy` typing (`strict = true` + `pydantic.mypy`).
- Ruff formatting and linting (`line-length = 100`).
- Timezone-aware UTC timestamps (`AwareDatetime` / `utc_now()`).
- Unknown information must be represented explicitly, never collapsed into negative findings.

## Open-Source License Status

The first public release requires explicit review and approval of its license.
See the [release readiness report](docs/release/MVP_RELEASE_READINESS.md).

