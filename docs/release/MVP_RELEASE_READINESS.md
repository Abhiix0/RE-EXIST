# RE:EXIST 0.1.0 MVP release readiness

The local `feat/final-mvp-integration` branch is available for developer acceptance. The starting commit is `6be83c8`. The public release remains blocked pending explicit approval of
the license and publication, plus the release verification gaps below.

| Area | Readiness | Basis |
| --- | --- | --- |
| Standalone AFTERLIFE | READY | Offline pipeline and public CLI regression suites passed. |
| Standalone BEFORELIFE | READY | Creation research and CLI verified with deterministic provider fixtures. |
| Shared reasoning | PARTIAL | Deterministic orchestration passed. Optional live Groq and Ollama remain unavailable. |
| Cross-lifecycle intelligence | PARTIAL | Both directions tested with fixtures. Relationship matching and scoring still need broader field evaluation. |
| Unified CLI | READY | Verified command dispatch, JSON, terminal fallback, profile and feedback on Windows. |
| Dossiers | READY | Markdown, JSON and SQLite regeneration verified offline. |
| Persistence | READY | SQLite migrations, evidence, history and one parent row per linked investigation verified. |
| Security | PARTIAL | Defense regressions and available release checks passed within their documented scope. |
| Packaging | READY | Wheel and source distribution built and installed in separate Windows 3.12 environments. |
| Public release | BLOCKED | License and publication approvals remain open. |

The [PRD matrix](MVP_REQUIREMENT_RECONCILIATION.md) records acceptance against
the original requirements. The [checkpoint ledger](../development/FINAL_MVP_PROGRESS.md)
records local Git references. The [intelligence evaluation](../evaluation/FINAL_INTELLIGENCE_EVALUATION.md)
records what was actually tested. No package was uploaded and no license was selected.

## Verification and limits

- Locked sync, Ruff lint and format checks, strict mypy, pytest and `uv build`
  passed. Windows x64 CPython 3.12.13 reported 636 passed and three opt-in
  live skips. The coverage run measured 91% statement coverage across the
  reexist package with 991 of 10,526 statements uncovered. An optional SOCKS
  dependency warning from urllib3 remains.
- Windows x64 CPython 3.13.14 also passed 636 tests with three opt-in live
  skips. Linux, macOS and Python 3.14+ execution are unverified in this
  workspace. See [platform verification](PLATFORM_VERIFICATION.md).
- The wheel and source distribution both installed independently into new
  Windows environments using locked runtime constraints. Installed help,
  version, configuration JSON and empty history worked from outside the
  checkout. See [distribution verification](DISTRIBUTION_VERIFICATION.md).
- The public GitHub opt-in suite passed all three live cases separately.
  Bounded BEFORELIFE research also reached public GitHub, Hacker News and
  Stack Exchange. The bounded live EXPLORE call reached its seed request
  budget before verifying a relationship. Successful linked discovery
  was verified with fixtures. Groq and Ollama live checks were unavailable.
  See the [intelligence evaluation](../evaluation/FINAL_INTELLIGENCE_EVALUATION.md).
- The OSV audit found an advisory in the previously locked development
  pytest version. The refreshed dev lock returned zero findings across
  60 public PyPI versions. The current tracked-tree secret pattern scan
  returned zero matches. Public URL DNS validation remains separate from
  transport resolution, and request accounting for opaque search library
  calls is per invocation. See [security verification](SECURITY_VERIFICATION.md).

The [installation guide](INSTALLATION.md) includes installation into a new
virtual environment and a bounded offline acceptance path.

## Manual acceptance

Run these from an installed environment. For network-backed workflows,
choose a repository or domain relevant to the team and use approved providers.

```text
reexist --version
reexist config --json
reexist beforelife inspect "Dependency management problems" --max-requests 15
reexist afterlife inspect owner/repository --max-requests 20
reexist explore "Dependency management problems" --max-requests 30
reexist history list --json
reexist compare INVESTIGATION_ID --max-requests 35
reexist dossier show INVESTIGATION_ID
reexist dossier export INVESTIGATION_ID --format markdown -o opportunity.md
reexist dossier export INVESTIGATION_ID --format json
reexist history evidence INVESTIGATION_ID
reexist profile set --language Python --hours-per-week 4
reexist profile show --json
reexist feedback INVESTIGATION_ID --comment "Confirm the licensing terms" --rating 4
reexist feedback INVESTIGATION_ID --list
reexist explore "Dependency management" --repository owner/repository --max-requests 1 --json
```

The last example uses the one-request seed path and produces partial findings.
Interrupt an in-progress investigation with Ctrl+C to verify exit 130.
PowerShell can validate JSON with `reexist config --json | ConvertFrom-Json`.
Use `--inference` with an available Ollama model or with authorized Groq
configuration and `--allow-paid`. See the [installation guide](INSTALLATION.md)
for setup and [product CLI](../integration/PRODUCT_CLI.md) for command semantics.

## Review paths

- `src/reexist/runtime.py` and `src/reexist/tools/budget.py` own runtime
  composition and request accounting.
- `src/reexist/agent/orchestrator.py`, `cross_lifecycle_research.py` and
  `strategy_assessments.py` link research and retain strategy-specific findings.
- `src/reexist/scoring/verdicts.py` and `confidence.py` apply evidence and
  eligibility gates.
- `src/reexist/memory/database.py` and `repositories.py` contain migrations
  and the single parent storage transaction.
- `src/reexist/cli/app.py` and `src/reexist/dossiers/saved.py` expose
  user workflows and provider-free dossier regeneration.
