# AFTERLIFE Provider & MVP Feasibility Review (A01R.03)

> **Scope Note:** This review covers AFTERLIFE data providers and Python-first MVP boundaries. It does **not** claim completion of the full shared PRD P00 research phase, which also depends on BEFORELIFE web-research provider selection and joint scoring calibration.

## 1. Provider Feasibility Matrix

| Provider / Tech | Auth Required | Cost | Verified Status | Key Limitations & Assumptions |
|---|---|---|---|---|
| **GitHub REST API (`2022-11-28`)** | Optional (`GITHUB_TOKEN`) | Free tier | **Verified live** (`octocat/Hello-World` smoke test passed) | 60 req/hr unauthenticated, 5,000 req/hr authenticated; 1,000-result search cap; empty repo commits return `409`; empty contributors return `204` |
| **PyPI JSON API** (`pypi.org/pypi/<pkg>/json`) | None | Free | **Assumed from docs** (not live-tested in A01R) | Provides release history, `requires_python`, `project_urls`, `yanked` flags; does **not** provide download counts |
| **PyPI Usage / Downloads** (`pypistats.org` / BigQuery) | Varies | Free tier / quota | **Unverified** | External third-party quotas/rate limits; must remain optional and never fabricated |
| **OSV API** (`api.osv.dev/v1/query`) | None | Free | **Assumed from docs** (not live-tested in A01R) | Uses `POST` JSON queries; empty response means no known advisories in OSV, **not** proof of security |
| **deps.dev API** (`api.deps.dev/v3/`) | None | Free | **Assumed from docs** (not live-tested in A01R) | Provides dependency graphs and license metadata; coverage varies by ecosystem/version |
| **SPDX Identifiers** | N/A | Free | **Standard** | `NOASSERTION` or missing license does not grant modification/redistribution rights |
| **Python `ast` & `sqlite3`** | N/A | Free (stdlib) | **Verified** | Read-only static parsing (`ast`) cannot prove runtime compatibility; `sqlite3` provides zero-cost local persistence |

## 2. Bounded Competitive Overlap

- **CHAOSS / Augur / GrimoireLab**: Focused on organizational/community health metrics rather than individual developer revival/modernization decisions.
- **OpenSSF Scorecard**: Focused on supply-chain security posture, not surviving user demand or recovery roadmaps.
- **Libraries.io / deps.dev**: Focused on package dependency graphs and metadata, not dormant repository archaeology or build-vs-revive strategy comparison.
- **AFTERLIFE differentiation**: Combines dormancy classification, historical archaeology, surviving demand signals, read-only static inspection, and recovery feasibility into evidence-backed options for RE:EXIST's single reasoning agent.

## 3. Recommended Python-First MVP Boundaries

- **Included**: Python open-source repositories on GitHub, Python manifests (`pyproject.toml`, `requirements.txt`, `setup.cfg`, `Pipfile`, lockfiles), Python `ast` static inspection, PyPI/deps.dev/OSV read-only adapters, local SQLite persistence, and Typer/Rich CLI.
- **Deferred**: Non-Python AST/tree-sitter parsing, live code execution, automated PR/fork creation, cloud databases, and GUI dashboards.

