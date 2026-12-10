# AFTERLIFE Release Readiness Assessment (A14.03)

This document records the A14 assessment. The A15 verification and current integration limits appear in the [integration handoff](../integration/AFTERLIFE_A15_HANDOFF.md) and [evaluation](../evaluation/AFTERLIFE_A15_EVALUATION.md).

## Summary

The AFTERLIFE foundation (`A01`–`A14`) is **independently usable, verified, and packaged** on branch `feat/afterlife-github-client`. Full public RE:EXIST release remains dependent on BEFORELIFE, shared agent orchestration, global scoring, dossier rendering, and joint license approval.

## Verification Checklist

- **Packaging**: `uv build` produces `dist/reexist-0.1.0-py3-none-any.whl` and `dist/reexist-0.1.0.tar.gz` via Hatchling.
- **Dependencies**: Only `httpx>=0.28,<1.0` and `pydantic>=2.10,<3.0` are required at runtime (plus Python 3.12+ stdlib `sqlite3`, `ast`, `tomllib`, `argparse`).
- **Quality Gates**: `uv sync --locked`, `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy src`, and `uv run pytest` all pass without live network calls or credentials.
- **Security**: Read-only operations only, no execution of untrusted repository code, `SecretStr` + header-injection checks, parameterized SQLite queries, and credential-free `ProviderCache`.

## Outstanding Shared Decisions

1. **Open-source license**: Intentionally unselected; awaiting joint approval (Apache-2.0 or MIT recommended).
2. **Provisional shared contracts (`reexist.models`)**: Awaiting joint Phase P01 lock.
3. **Shared integration**: Connecting `AfterlifeToolset` into `reexist.agent`, `reexist.scoring`, and `reexist.dossiers` (owned by Developer B).

