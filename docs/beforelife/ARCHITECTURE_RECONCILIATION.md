# BEFORELIFE Architecture Reconciliation (B01.01)

**Date:** 2026-12-10
**Branch:** `feat/beforelife-engine`
**Base Commit:** `751e223` (includes `main` `38daca0` + `feature/shared-http-infrastructure`)

---

## 1. Reconciled Infrastructure vs. Earlier P01 Documents

Earlier P01 documents (`docs/beforelife/IMPLEMENTATION_PLAN.md`, `P01_UPDATED_INTEGRATION_AUDIT.md`) noted several gaps that have since been implemented by Developer A and merged into `main` (`38daca0`):

| Earlier Gap | Actual Current Implementation | BEFORELIFE Action |
|---|---|---|
| Global GitHub issue search missing | `search_issues(transport, query, options=GitHubIssueSearchOptions(...))` in `reexist.intelligence.github.issue_search` | **Reuse directly** in B01.06 & B02.02; do not implement a second `/search/issues` client. |
| GitHub Discussions missing | `GitHubDiscussionsClient` in `reexist.intelligence.github.discussions` (takes `RequestBudgetTracker`, uses `SharedHttpTransport`) | **Reuse directly** when a `GITHUB_TOKEN` is configured; degrade gracefully when unauthenticated. |
| PyPI / OSV / deps.dev missing | `PyPIClient` (`intelligence.pypi`), `OSVClient` (`intelligence.osv`), `DepsDevClient` (`intelligence.depsdev`) all implemented | **Reuse directly** in B01.06, B05, and B08. |
| `dossiers/__init__.py` missing | Present and tracked (`68243e5`). | Resolved. |
| SQLite persistence stub | `SQLiteDatabase`, `InvestigationRepository`, `EvidenceRepository`, `ProviderCache` implemented in `reexist.memory` | **Reuse `InvestigationRepository.save_result()`** in B10.04; do not create a second DB. |
| Shared HTTP & Budget | `SharedHttpTransport`, `RetryPolicy`, `RequestBudgetTracker` implemented in `reexist.tools` | **Reuse** for all web retrieval, HN, Stack Exchange, Discourse, and search providers. |

---

## 2. Shared Contract Status

`src/reexist/models/` already contains all approved P01-D shared contracts (`SourceMetadata`, `ProblemStatement`, `ProblemCluster`, `DemandAssessment`, `CompetitorAssessment`, `MVPPlan`, `OpportunityAssessment`, `ScoreBreakdown`, `ConfidenceAssessment`, `OpportunityVerdict`, `EvidenceRecord`, `AlternativeSolution`, `FeasibilityAssessment`, `InvestigationResult`).

**No breaking changes to `src/reexist/models/` are needed for B01–B10.** Internal BEFORELIFE stage models (e.g., `DiscoveryCandidate`, `ProblemObservation`, `BeforelifeInvestigationOutput`) will live inside `src/reexist/beforelife/` and adapt cleanly to `InvestigationResult` at the B10.04 boundary.

---

## 3. Execution Plan for B01–B10

1. **B01 (Web Research Infrastructure):**
   - Define typed research contracts (`SearchRequest`, `SearchResult`, `WebPageDocument`, `ExtractedContent`, `ResearchDiagnostic`, `ProviderAvailability`) in `reexist.tools.research`.
   - Implement bounded `DDGS` web search provider (`reexist.tools.research.search`), SSRF-safe `SharedHttpTransport`-based webpage retriever (`reexist.tools.research.retrieval`), `Trafilatura` content extractor (`reexist.tools.research.extraction`), and a thin BEFORELIFE intelligence adapter (`reexist.beforelife.intelligence`) consuming Developer A's `GitHubClient`, `search_issues`, `GitHubDiscussionsClient`, `PyPIClient`, and `DepsDevClient`.
   - Add public technical forum adapters (Hacker News Algolia & Stack Exchange v2.3) using `SharedHttpTransport` + `RequestBudgetTracker`.
2. **B02–B09 (BEFORELIFE Investigation Stages):**
   - Implement deterministic-first modular stages under `src/reexist/beforelife/` (`discovery`, `clustering`, `demand`, `solutions`, `gaps`, `adversarial`, `feasibility`, `mvp`).
3. **B10 (BEFORELIFE Investigation Engine & Handoff):**
   - Wire `BeforelifePipeline` (`run_detailed()` + `investigate(request) -> InvestigationResult`) with shared `RequestBudgetTracker`, cancellation/partial preservation, optional `InvestigationRepository` persistence, standalone evaluation suite, and `docs/integration/BEFORELIFE_ENGINE_HANDOFF.md`.
