# BEFORELIFE Testing Strategy & Acceptance Criteria (P01 Proposal)

**Phase:** P01 — Architecture and Shared Contracts
**Status:** Proposed for Joint Review

---

## 1. Testing Strategy

All automated tests must run **without external API keys, paid services, or live network access** (`tests/unit/` and `tests/integration/`), using deterministic HTTPX `MockTransport` / fixture payloads. Live evaluation benchmarks in `tests/evaluation/` will be gated behind `@pytest.mark.evaluation`.

### 1.1 Independent BEFORELIFE Unit Tests (`tests/unit/beforelife/`)
- **BL-01 Discovery & Normalization**: Verify extraction of `ProblemStatement` from HN/SE/GitHub/Discourse fixtures, UTC timestamp normalization, and stripping of HTML/control characters.
- **BL-02 Clustering & Deduplication**: Verify identical/cross-posted URLs and near-duplicate text hash to the same `ProblemCluster` without inflating `independent_source_count`. Verify unrelated problems sharing a keyword (e.g., "Docker") are **not** merged.
- **BL-03 Demand Validation**: Verify separation of high-upvote single-thread hype from multi-source independent reports; verify `is_unresolved=None` when status cannot be confirmed.
- **BL-04 / BL-05 Solutions & Gaps**: Verify `AlternativeSolution` extraction from PyPI/GitHub/web fixtures and gap mapping without inventing unsupported features.
- **BL-06 Adversarial Validation**: Verify contradictory evidence is preserved (`is_contradictory=True`) and adequate existing solutions trigger `existing_solutions_sufficient=True` / `PASS` recommendation.
- **BL-07 / BL-08 Feasibility & MVP**: Verify `FeasibilityAssessment` tracks `UNKNOWN` separately from `INFEASIBLE` and `MVPPlan` enforces non-empty `target_users`, `core_functionality`, and `non_goals`.
- **Scoring & Dossiers**: Verify deterministic `ScoreBreakdown` arithmetic, separation of `ConfidenceLevel` from `weighted_total`, and Markdown/JSON dossier schema compliance.

### 1.2 Shared Contract & Infrastructure Integration Tests (`tests/integration/`)
Must explicitly cover all 9 required verification dimensions:
1. **Model Validation**: Strict `extra="forbid"`, `AwareDatetime` rejection of naive datetimes, `[0.0, 1.0]` confidence bounds, and `ScoreBreakdown` weight-sum (`1.0`) validation.
2. **Serialization**: Full JSON round-trip (`model_dump_json()` → `model_validate_json()`) for `InvestigationResult` containing `OpportunityAssessment`, `ScoreBreakdown`, `ConfidenceAssessment`, and `OpportunityVerdict`.
3. **Evidence Provenance**: Every `ProblemStatement`, `DemandAssessment`, `AlternativeSolution`, and `OpportunityVerdict` resolves `EvidenceReference.evidence_id` to an `EvidenceRecord` in `InvestigationResult.evidence`.
4. **Missing Data**: Partial/incomplete API payloads produce `FeasibilityStatus.UNKNOWN`, `ConfidenceLevel.INSUFFICIENT`/`LOW`, and populated `unknowns` rather than `0.0` or `False` coercion.
5. **Contradictory Evidence**: Mixed supporting and contradicting `EvidenceRecord`s lower `ConfidenceLevel` and appear in `DemandAssessment.contradictory_evidence_refs`.
6. **API Failures**: Simulated HTTP `500`/`502` or malformed JSON from one adapter records `InvestigationError(severity=RECOVERABLE)` and preserves valid findings from remaining adapters (`InvestigationStatus.PARTIAL`).
7. **Rate Limiting**: Simulated HTTP `429` with `Retry-After` and Stack Exchange `backoff` JSON field trigger bounded waits/retries and respect `InvestigationBudget.max_requests`.
8. **Provider Independence**: `reexist.beforelife` and `reexist.scoring` execute end-to-end with a deterministic mock/test model in `pydantic-ai` (`TestModel`) without Ollama or Groq credentials.
9. **Cross-Foundation Compatibility**: `BEFORELIFE` and `AFTERLIFE` both emit valid `InvestigationResult` payloads consumable by `reexist.scoring`, `reexist.dossiers`, and `reexist.memory`.

---

## 2. Phase Exit Acceptance Criteria

### P01 Exit Criteria (Current Phase)
- [x] `ARCHITECTURE.md`, `DATA_CONTRACTS.md`, `IMPLEMENTATION_PLAN.md`, and `ACCEPTANCE_CRITERIA.md` created in `docs/beforelife/`.
- [ ] Both developers review and approve shared contract additions in `DATA_CONTRACTS.md`.
- [ ] Both developers agree on `reexist.tools` vs. `reexist.intelligence` boundary.
- [ ] Baseline CI cleanup plan approved.

### P02 Exit Criteria (Research Infrastructure)
- [ ] `HttpClient`, `RateLimiter`, `RetryPolicy`, and SSRF/URL guard implemented and unit-tested.
- [ ] HN Algolia, Stack Exchange v2.3, Discourse, DuckDuckGo (`ddgs`), and Trafilatura adapters implemented with mocked fixtures.
- [ ] Zero live network calls in `tests/unit/` and `tests/integration/`.
- [ ] `ruff check .`, `ruff format --check .`, `mypy src`, and `pytest` all pass with 0 errors.

### P03-A Exit Criteria (BEFORELIFE Core)
- [ ] `BL-01` through `BL-08` implemented modularly under `src/reexist/beforelife/`.
- [ ] Every claim traces to `EvidenceRecord` or explicit `MISSING_INFORMATION`.
- [ ] Adversarial validation (`BL-06`) demonstrably rejects weak/already-solved fixture cases.
- [ ] All unit and integration tests pass under strict `mypy` and `ruff`.
