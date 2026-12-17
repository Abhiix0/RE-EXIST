# BEFORELIFE Engine Standalone Handoff (B10.06)

**Branch:** `feat/beforelife-engine`
**Status:** Standalone BEFORELIFE engine (B01–B10) complete; stopped at **Merge Gate B10** prior to B11 (`feat/shared-agent`).

For current opt-in model classification and shared scoring, see
[B12](../agent/B12_HANDOFF.md) and [B13](../agent/B13_HANDOFF.md). The
standalone investigation and persistence interfaces below remain supported.

---

## 1. Public Interfaces

Import from `reexist.beforelife`:

- **`open_beforelife_pipeline(request, *, github_config=None, pypi_config=None, enable_web_search=True, http_transport=None)`**
  Async context manager composing one shared `RequestBudgetTracker` (`RequestBudgetTracker.from_investigation_budget(request.budget)`), `SharedHttpTransport`, `GitHubClient`, optional `GitHubDiscussionsClient` (when `GITHUB_TOKEN` is configured), `PyPIClient`, `HackerNewsForumAdapter`, `StackExchangeForumAdapter`, `DDGSWebSearchProvider`, and `BeforelifePipeline`.
- **`BeforelifePipeline`**:
  - `run_detailed(request: InvestigationRequest) -> BeforelifeInvestigationOutput`: Executes `BL-01`–`BL-08` within `request.budget.max_duration_seconds`, returning typed stage outputs (`observations`, `clusters`, `demand`, `solutions`, `competitors`, `adversarial`, `feasibility`, `mvp_output`, `assessment`, `evidence`, `unknowns`, `errors`, `partial_info`).
  - `investigate(request: InvestigationRequest, *, repository: InvestigationRepository | None = None) -> InvestigationResult`: Runs `run_detailed()`, adapts to the shared `InvestigationResult` contract (`beforelife_assessment` populated), and optionally persists via Developer A's `InvestigationRepository.save_result()`.
  - `to_investigation_result(request, output, *, cancelled=False) -> InvestigationResult`: Pure adapter preserving `opportunity_score=None` so `reexist.scoring` (B13) remains the single scoring authority.
- **Web Research Infrastructure (`reexist.tools.research`)**:
  - `WebSearchProvider` / `DDGSWebSearchProvider` (logical 1-unit budget accounting; `exact_http_accounting=False`).
  - `WebRetriever` / `PublicWebRetriever` (SSRF protection, DNS private-IP blocking, content-type validation, `SharedHttpTransport` size/budget enforcement, no auth/paywall bypass).
  - `ContentExtractor` / `TrafilaturaContentExtractor` (bounded HTML input/output, untrusted text sanitization, UTC timestamp normalization).

---

## 2. Shared Dependencies Consumed (Zero Duplication)

- `reexist.models` (P01-D shared Pydantic v2 contracts)
- `reexist.tools.http.SharedHttpTransport` & `reexist.tools.budget.RequestBudgetTracker`
- `reexist.intelligence.github` (`GitHubClient`, `search_issues`, `GitHubDiscussionsClient`)
- `reexist.intelligence.pypi` (`PyPIClient`) & `reexist.intelligence.depsdev` (`DepsDevClient` via `BeforelifeIntelligenceGateway`)
- `reexist.memory` (`InvestigationRepository`)

---

## 3. Evidence, Partial Results & Cancellation Semantics

- Every `ProblemObservation` produces an `EvidenceRecord` with `ClaimEpistemicStatus.VERIFIED_OBSERVATION` for direct source extracts (`is_model_interpretation=False`).
- Adversarial counter-evidence (`BL-06`) is tagged `is_contradictory=True` and preserved alongside supporting evidence.
- Provider failures, timeouts, and `RequestBudgetExhaustedError` transition `InvestigationResult.status` to `InvestigationStatus.PARTIAL` with `PartialResultInfo` populated and all collected evidence retained.
- `asyncio.CancelledError` raises `BeforelifeInvestigationCancelled(result)` carrying partial `InvestigationResult` (`status=CANCELLED`).

---

## 4. Known Limitations & Next Integration Prerequisites (B11+)

1. **Deterministic Heuristic Extraction/Clustering (Pre-B11):** `BL-01`–`BL-09` currently operate deterministically without LLM calls; LLM-assisted semantic extraction and synthesis will plug in via `reexist.agent` (B11–B12).
2. **Global Scoring & Dossiers:** `BeforelifePipeline` emits provisional verdicts. B13 assessment runs through `AgentOrchestrator`. B16 dossiers consume either result and label its recommendation authority. [Dossier handoff](DOSSIER_HANDOFF.md)
3. **DDGS Opaque HTTP:** `ddgs` performs internal HTTP calls, so exact per-hop HTTP byte/request accounting is unavailable (`exact_http_accounting=False`, 1 logical query unit consumed per search).
4. **GitHubClient Local Budget:** Standalone `GitHubClient` still uses its own `GitHubTransport` counter; `GitHubDiscussionsClient` and `SharedHttpTransport` adapters share `RequestBudgetTracker`.
