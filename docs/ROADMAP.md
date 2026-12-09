# RE:EXIST Development Roadmap

This roadmap aligns the Phase 00 engineering foundation with the phases defined in [PRD.md](../PRD.md).

## Phase Status Overview

| Phase | Deliverable | Status | Primary Owner |
|---|---|---|---|
| **Phase 00** | Shared engineering foundation (layout, tooling, CI, provisional contracts, docs) | **Completed** | Shared |
| **Phase A01** | Read-only asynchronous GitHub intelligence client (`reexist.intelligence.github`) | **Completed** | Abhi |
| **P00 (PRD)** | Competitive research, feasibility, and scope validation | Pending | Shared |
| **P01** | Lock shared data contracts and architecture decisions | Pending | Shared |
| **P02** | Research tools, evidence storage, and provider integrations (GitHub, PyPI, deps.dev, OSV) | Pending | Shared / Abhi |
| **P03-A** | `BEFORELIFE` module (problem discovery, clustering, demand validation, alternatives, MVP) | Pending | Developer B |
| **P03-B** | `AFTERLIFE` module (repository discovery, dormancy classification, archaeology, license, recovery) | Pending | Abhi |
| **P04** | Single-agent orchestration and investigation budget controls | Pending | Developer B / Shared |
| **P05** | Cross-lifecycle intelligence and strategy comparison (`EXPLORE`, `COMPARE`) | Pending | Shared |
| **P06** | Opportunity scoring, confidence evaluation, and dossier generation | Pending | Developer B / Shared |
| **P07** | Full `reexist` CLI, local SQLite persistence, and user feedback loop | Pending | Abhi |
| **P08** | Security hardening and real-world evaluation suite | Pending | Shared |
| **P09** | Final documentation, license selection, packaging, and initial release | Pending | Shared / Abhi |

## Parallel Development Readiness

After Phase 00:
- **Abhi** can immediately implement `intelligence/` read-only adapters, `afterlife/` dormancy/archaeology logic, and `memory/` SQLite schemas against `reexist.models`.
- **Developer B** can immediately implement `beforelife/` discovery/clustering logic, `scoring/` rubrics, and `dossiers/` renderers against `reexist.models`.
- Both developers should treat `reexist.models` as provisional and coordinate any schema changes via PR review before locking in P01.

