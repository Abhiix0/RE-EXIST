# RE:EXIST Development Roadmap

This roadmap aligns the Phase 00 engineering foundation with the phases defined in [PRD.md](../PRD.md).

## Phase Status Overview

| Phase | Deliverable | Status | Primary Owner |
|---|---|---|---|
| **Phase 00** | Shared engineering foundation (layout, tooling, CI, provisional contracts, docs) | **Completed** | Shared |
| **Phase A01** | Read-only asynchronous GitHub intelligence client (`reexist.intelligence.github`) | **Completed** | Abhi |
| **A15** | Standalone AFTERLIFE integration hardening and provider handoff | Implemented with live coverage limits | Abhi |
| **P00 (PRD)** | Competitive research, feasibility, and scope validation | Pending | Shared |
| **P01** | Lock shared data contracts and architecture decisions | Pending | Shared |
| **P02** | Research tools, evidence storage, and provider integrations (GitHub, PyPI, deps.dev, OSV) | Integrated with shared request budgets and SQLite. Provider coverage varies. | Shared / Abhi |
| **P03-A** | `BEFORELIFE` module (problem discovery, clustering, demand validation, alternatives, MVP) | **Completed** (B01–B10) | Developer B |
| **P03-B** | `AFTERLIFE` module (repository discovery, dormancy classification, archaeology, license, recovery) | **Completed** (A01–A16). Agent integration via `AgentOrchestrator` ready. | Abhi |
| **P04** | Single-agent orchestration and investigation budget controls | Shared production runtime, bounded linked research and opt-in model-assisted classification implemented. | Shared |
| **P05** | Cross-lifecycle intelligence and strategy comparison (`EXPLORE`, `COMPARE`) | Fixture-backed linked discovery and strategy assessments. Live smoke coverage stopped at the seed allocation. | Shared |
| **P06** | Opportunity scoring, confidence evaluation, and dossier generation | Evidence-backed exports and fixture calibration verified. Empirical calibration remains open. | Shared |
| **P07** | Full `reexist` CLI, local SQLite persistence, and user feedback loop | Both foundations, linked research, history, dossiers, preferences and feedback exposed in the CLI. | Shared |
| **P08** | Security hardening and real-world evaluation suite | Offline security and intelligence regressions passed. Public provider smoke coverage and optional inference restrictions documented. | Shared |
| **P09** | Final documentation, license selection, packaging, and initial release | Windows builds and clean installs verified. Candidate awaits developer acceptance and public release decisions. | Shared / Abhi |

## Parallel Development Readiness

After Phase 00:
- **Abhi** can immediately implement `intelligence/` read-only adapters, `afterlife/` dormancy/archaeology logic, and `memory/` SQLite schemas against `reexist.models`.
- **Developer B** can immediately implement `beforelife/` discovery/clustering logic, `scoring/` rubrics, and `dossiers/` renderers against `reexist.models`.
- Both developers should treat `reexist.models` as provisional and coordinate any schema changes via PR review before locking in P01.

