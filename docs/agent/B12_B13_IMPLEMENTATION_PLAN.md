# B12 & B13 Implementation Plan

**Branch:** `feat/shared-agent`
**Status:** Historical implementation plan with an audited requirement map.
**Prerequisites:** B11.01–B11.05 complete (commit `fba04f8`), 417 tests passing

## Implementation audit

The PRD, shared contracts and handoffs take precedence over speculative field
names and implementation sketches below. Checkpoint counts are planning
estimates. The checklists below capture the original proposed gates. See the
[B12 handoff](B12_HANDOFF.md) and [B13 handoff](B13_HANDOFF.md) for the current
implementation and test paths.

| Requirement | Audited implementation |
|---|---|
| B12-R01–R03, R07 | `reexist.agent.model_factory`, `model_executor`, and `runtime` use the locked PydanticAI v2 SDKs. HTTPX and HTTPX2 wrappers delegate to the same shared transport and tracker. `test_agent_model_binding.py` drives the actual SDKs offline. |
| B12-R04, R06, R08 | `reexist.agent.extraction` implements the typed classification stage. BEFORELIFE opts in through its composition factory. Tests cover invalid output, sanitized input, failure, budget and cancellation. |
| B12-R05 | `reexist.agent.synthesis` attaches `comparison_synthesis` only for COMPARE. Evidence references preserve disputes and duplicated source claims. Different proposed strategies alone do not imply contradictory facts. |
| B13-R01–R04 | Reuse shared `ScoreBreakdown`, `ConfidenceAssessment` and `OpportunityVerdict`. Missing dimensions remain explicit. `EvidenceRecord` has no `claim_type`; typed demand assessments and identified demand signals drive demand scoring. |
| B13-R05–R08 | Orchestrator computes the structured score, confidence and verdict from published results. `confidence_assessment` and the existing top-level fields remain authoritative. Dossier rendering and cross-foundation tracker unification remain separate work. |

---

## 1. Overview

This document defines the authoritative requirements, acceptance criteria, and implementation sequence for:

- **B12 (LLM-Assisted Extraction)**: Bind real model executors (`pydantic-ai-slim`), route HTTP through `SharedHttpTransport`, override `execute_model_assisted` on reasoning stages, implement COMPARE cross-evidence synthesis.
- **B13 (Scoring Engine)**: Implement deterministic opportunity scoring rubric, confidence evaluation, and unified verdict resolver according to PRD sections 14–16.

Both phases integrate with the shared agent foundation (B11) and preserve all existing architectural boundaries:
- AFTERLIFE and GitHub intelligence remain Abhi-owned; no modifications to `src/reexist/intelligence/github/` or AFTERLIFE internals.
- BEFORELIFE and AFTERLIFE foundations consume scoring via the orchestrator; they do not import `reexist.scoring` directly.
- All tests remain offline-first and deterministic using `MockModelExecutor` and test fixtures.

---

## 2. Source Requirements

### B12 Requirements (Derived from PRD + ARCHITECTURE + B11 Handoff)

| Requirement ID | Source | Requirement |
|---|---|---|
| B12-R01 | PRD §20, ARCHITECTURE §58 | Add `pydantic-ai-slim` dependency with provider-limited extras (OpenAI-compatible for Ollama, Groq, OpenAI-compatible providers). No full `pydantic-ai` meta-package. Pin compatible with Python 3.12 and Pydantic 2.10+. |
| B12-R02 | B11 Handoff §9, PROVIDER_CONFIGURATION.md | Construct executable models from `ModelProviderConfig`; integrate with `AgentRuntime` to replace `MockModelExecutor` in production paths. |
| B12-R03 | B11 Handoff §9, ARCHITECTURE §61 | Route model API traffic through `SharedHttpTransport` to enforce request budgets and response size limits. |
| B12-R04 | B11 Handoff §4, §9 | Override `execute_model_assisted()` on `DeterministicReasoningStage` subclasses; delegate to `AgentRuntime.run_task()`. Sanitize untrusted inputs via `UntrustedTextSanitizer.sanitize_for_prompt()`. Tag results as `EpistemicTag.MODEL_ASSISTED`. |
| B12-R05 | B11 Handoff §5, ARCHITECTURE §60 | Implement COMPARE cross-evidence synthesis: reconcile contradictory evidence from BEFORELIFE/AFTERLIFE results, produce merged `InvestigationResult` with synthesis rationale in `partial_info` or dedicated field. |
| B12-R06 | PRD §23, ARCHITECTURE §Security | Prevent prompt injection from external content (repo READMEs, issue text, web pages). Redact secrets before logging model inputs/outputs. |
| B12-R07 | PRD §24, B11 Handoff §3 | Preserve budget enforcement: model requests count against `max_requests` and `max_tokens`; failures preserve partial results with structured errors. |
| B12-R08 | ARCHITECTURE §Testability | Provide offline test coverage using `MockModelExecutor` and deterministic fixtures; no mandatory paid provider calls in CI. |

### B13 Requirements (Derived from PRD §14–16, ROADMAP P06)

| Requirement ID | Source | Requirement |
|---|---|---|
| B13-R01 | PRD §14 | Implement deterministic 6-dimension scoring rubric: Evidence of demand (25%), Unmet need (20%), Technical feasibility (20%), Competitive differentiation (15%), Engineering effort feasibility (10%), Long-term usefulness (10%). Each dimension 0–100 scale. |
| B13-R02 | PRD §15 | Implement 4-level confidence assessment: High (multiple reliable sources), Moderate (relevant evidence, some uncertainties), Low (limited/indirect/contradictory), Insufficient (cannot produce defensible recommendation). |
| B13-R03 | PRD §16 | Implement unified verdict resolver supporting 9 verdicts: BUILD, REVIVE, MODERNIZE, REIMAGINE, EXTEND, PROTOTYPE, INVESTIGATE, PRESERVE, PASS. Each verdict requires justification + evidence + uncertainty. |
| B13-R04 | PRD §14, §15 | Confidence is independent of suitability score; unknown is not negative. Avoid unsupported precision. Apply legal/technical eligibility gates separately from scoring. |
| B13-R05 | BEFORELIFE_ENGINE_HANDOFF.md §4 | Scoring engine is the single scoring authority; BEFORELIFE and AFTERLIFE leave `opportunity_score=None` until orchestrator delegates to scoring. |
| B13-R06 | PRD §18 | Major factual claims in scoring rationale must be traceable to `EvidenceRecord` entries. Distinguish verified observations, reasonable inferences, unverified assumptions, missing information. |
| B13-R07 | PRD §27, ROADMAP | Shared component; both BEFORELIFE and AFTERLIFE consume via orchestrator. No cross-foundation internal imports. |
| B13-R08 | ARCHITECTURE §Testability | Deterministic scoring with fixtures covering positive/negative/ambiguous cases. No model calls in scoring rubric. |

---

## 3. B12 Implementation Phases

### B12.01 — Dependency and Model Binding

**Scope:**
1. Add `pydantic-ai-slim` to `pyproject.toml` with OpenAI-compatible extra (for Ollama, Groq, OpenAI-compatible providers).
2. Pin version compatible with Python 3.12, Pydantic >=2.10,<3.0.
3. Create `src/reexist/agent/model_factory.py`:
   - `create_pydantic_ai_model(provider: ModelProvider) -> PydanticAIModelT`: Construct executable model from provider descriptor.
   - Support `ollama`, `groq`, `openai_compatible` provider kinds; raise for `test` provider (use `MockModelExecutor` in tests).
4. Create `src/reexist/agent/model_executor.py`:
   - `PydanticAIModelExecutor(ModelExecutor)`: Adapts PydanticAI model to `ModelExecutor` protocol; routes HTTP through `SharedHttpTransport`.
   - Implements `async def execute(prompt: str, *, task: str) -> ModelExecutionResult`.
5. Update `AgentRuntime` to accept optional `ModelExecutor` override; default to `MockModelExecutor` if provider kind is `test`.

**Acceptance Criteria:**
- [ ] `uv lock` succeeds with `pydantic-ai-slim[openai]` or equivalent.
- [ ] `create_pydantic_ai_model(provider)` returns valid model for `ollama`, `groq`, `openai_compatible`.
- [ ] `PydanticAIModelExecutor` routes HTTP through injected `SharedHttpTransport`.
- [ ] Unit tests: construct models from configs, verify HTTP routing (mocked), validate `ModelExecutionResult` contract.
- [ ] Full test suite passes (417+ tests); no live model calls in CI.
- [ ] Ruff, mypy clean.

### B12.02 — Model-Assisted Reasoning Stage Implementation

**Scope:**
1. Create example model-assisted reasoning stage in `src/reexist/agent/extraction.py`:
   - `TextClassificationStage(DeterministicReasoningStage[TextClassificationInput, TextClassificationOutput])`:
     - Override `execute_model_assisted(runtime: AgentRuntime, input_data: TextClassificationInput) -> ReasoningResult[TextClassificationOutput]`.
     - Sanitize `input_data.text` via `UntrustedTextSanitizer.sanitize_for_prompt()`.
     - Construct prompt, call `runtime.run_task()`, parse response into typed output.
     - Tag result `EpistemicTag.MODEL_ASSISTED`.
     - Implement deterministic fallback if model unavailable; set `fallback_occurred=True`.
2. Create unit tests `tests/unit/test_agent_extraction.py`:
   - Test model-assisted path with `MockModelExecutor`.
   - Test prompt sanitization (injection patterns removed).
   - Test deterministic fallback.
   - Test budget exhaustion (partial result with error).

**Acceptance Criteria:**
- [ ] `TextClassificationStage.execute_model_assisted()` completes with `MockModelExecutor`.
- [ ] Prompt sanitization removes injection patterns (`ignore previous instructions`, API key patterns).
- [ ] Deterministic fallback sets `fallback_occurred=True`.
- [ ] Budget exhaustion raises `ModelBudgetExhaustedError`, preserves partial result.
- [ ] Unit tests: 10+ tests covering model-assisted, sanitization, fallback, budget.
- [ ] Full test suite passes; ruff, mypy clean.

### B12.03 — COMPARE Cross-Evidence Synthesis

**Scope:**
1. Extend `AgentOrchestrator._merge_explore_results()` to support optional synthesis step.
2. Create `src/reexist/agent/synthesis.py`:
   - `CrossEvidenceSynthesizer`: Reconciles contradictory evidence from BEFORELIFE/AFTERLIFE results.
   - Produces `SynthesisResult` with merged assessment, contradictions, resolution rationale.
3. Update `AgentOrchestrator.investigate()`:
   - For `COMPARE` mode: invoke `CrossEvidenceSynthesizer` after gathering both foundations' results.
   - Add `synthesis_rationale: str | None` field to `InvestigationResult.partial_info` or new `comparison_synthesis` field.
4. Create unit tests `tests/unit/test_agent_synthesis.py`:
   - Test contradictory evidence reconciliation (BEFORELIFE says BUILD, AFTERLIFE says REVIVE).
   - Test missing evidence handling (one foundation has INSUFFICIENT confidence).
   - Test identical findings (both say PASS with same evidence).

**Acceptance Criteria:**
- [ ] `CrossEvidenceSynthesizer` reconciles contradictory evidence from fixture results.
- [ ] `COMPARE` mode produces merged `InvestigationResult` with synthesis rationale.
- [ ] Unit tests: 8+ tests covering contradictions, missing evidence, identical findings.
- [ ] Orchestrator tests updated to verify synthesis invocation for COMPARE mode.
- [ ] Full test suite passes; ruff, mypy clean.

---

## 4. B13 Implementation Phases

### B13.01 — Scoring Rubric Engine

**Scope:**
1. Create `src/reexist/scoring/__init__.py`: Package exports.
2. Create `src/reexist/scoring/rubric.py`:
   - `OpportunityScorer`: Deterministic 6-dimension scorer.
   - `score_opportunity(result: InvestigationResult) -> ScoreBreakdown`: Implements PRD §14 weights.
   - `ScoreBreakdown(BaseModel)`: Fields for each dimension (0–100), weighted_total (0–100), dimension_rationales.
3. Scoring logic (deterministic heuristics):
   - **Evidence of demand (25%)**: Count `EvidenceRecord` entries with `claim_type=DEMAND_VALIDATION`, recency weighting.
   - **Unmet need (20%)**: Presence of `AlternativeSolution` entries with `limitations` populated; gap severity.
   - **Technical feasibility (20%)**: `FeasibilityAssessment.technical_complexity`, dependency availability, known blockers.
   - **Competitive differentiation (15%)**: Gap analysis, unique capabilities vs. alternatives.
   - **Engineering effort feasibility (10%)**: Effort estimate from MVP/recovery plan; alignment with developer profile.
   - **Long-term usefulness (10%)**: Maintenance burden, ecosystem maturity, license constraints.
4. Create unit tests `tests/unit/test_scoring_rubric.py`:
   - Test each dimension in isolation with fixture `InvestigationResult`.
   - Test weighted total calculation.
   - Test boundary cases (no evidence, contradictory evidence, missing fields).

**Acceptance Criteria:**
- [ ] `OpportunityScorer.score_opportunity(result)` returns valid `ScoreBreakdown` for BEFORELIFE result fixture.
- [ ] `OpportunityScorer.score_opportunity(result)` returns valid `ScoreBreakdown` for AFTERLIFE result fixture.
- [ ] Each dimension scores 0–100; weighted total respects PRD weights.
- [ ] Unknown/missing evidence scores neutrally (not negative).
- [ ] Unit tests: 15+ tests covering all 6 dimensions, boundary cases.
- [ ] Full test suite passes; ruff, mypy clean.

### B13.02 — Confidence Assessment

**Scope:**
1. Create `src/reexist/scoring/confidence.py`:
   - `ConfidenceEvaluator`: Implements PRD §15 4-level confidence.
   - `evaluate_confidence(result: InvestigationResult) -> ConfidenceLevel`: Returns HIGH, MODERATE, LOW, INSUFFICIENT.
2. Confidence logic (deterministic heuristics):
   - **HIGH**: ≥5 `EvidenceRecord` entries, multiple source types, no major contradictions, all critical claims supported.
   - **MODERATE**: 2–4 evidence entries, some uncertainties in `result.unknowns`, minor contradictions resolved.
   - **LOW**: 1 evidence entry, significant unknowns, unresolved contradictions in `is_contradictory=True` evidence.
   - **INSUFFICIENT**: Zero evidence entries, or critical claims unsupported, or irreconcilable contradictions.
3. Confidence is independent of score; a HIGH confidence PASS verdict is valid.
4. Create unit tests `tests/unit/test_scoring_confidence.py`:
   - Test each confidence level with fixture results.
   - Test confidence independence from score (high confidence + low score = PASS).
   - Test contradictory evidence handling (reduces confidence).

**Acceptance Criteria:**
- [ ] `ConfidenceEvaluator.evaluate_confidence(result)` returns correct level for fixture results.
- [ ] Confidence independent of `opportunity_score`.
- [ ] Contradictory evidence (`is_contradictory=True`) reduces confidence.
- [ ] Unit tests: 12+ tests covering all 4 levels, independence, contradictions.
- [ ] Full test suite passes; ruff, mypy clean.

### B13.03 — Unified Verdict Resolver

**Scope:**
1. Create `src/reexist/scoring/verdicts.py`:
   - `VerdictResolver`: Implements PRD §16 9-verdict logic.
   - `resolve_verdict(result: InvestigationResult, score: ScoreBreakdown, confidence: ConfidenceLevel) -> UnifiedVerdict`: Returns verdict with justification, evidence references, uncertainty.
2. Verdict decision tree (deterministic):
   - **BUILD**: BEFORELIFE mode, score ≥70, confidence ≥MODERATE, no adequate alternatives.
   - **REVIVE**: AFTERLIFE mode, score ≥70, confidence ≥MODERATE, dormant project with surviving value.
   - **MODERNIZE**: AFTERLIFE mode, score 50–69, outdated dependencies/runtime but recoverable.
   - **REIMAGINE**: EXPLORE/COMPARE mode, concept valid but implementation flawed.
   - **EXTEND**: Maintained alternative exists, specific gap identified, contribution feasible.
   - **PROTOTYPE**: Score 50–69, confidence LOW, requires validation experiment.
   - **INVESTIGATE**: Confidence INSUFFICIENT, requires additional evidence.
   - **PRESERVE**: AFTERLIFE mode, stable/complete, no changes needed.
   - **PASS**: Score <50, or adequate alternatives exist, or technical blockers, or confidence INSUFFICIENT + no promising leads.
3. Each verdict includes:
   - `justification: str`: Human-readable rationale.
   - `evidence_references: list[str]`: IDs of supporting `EvidenceRecord` entries.
   - `uncertainty: str | None`: Explicit uncertainty statement if applicable.
4. Create unit tests `tests/unit/test_scoring_verdicts.py`:
   - Test each verdict with fixture results.
   - Test verdict justification traceability to evidence.
   - Test uncertainty handling (LOW confidence → INVESTIGATE/PASS with uncertainty).

**Acceptance Criteria:**
- [ ] `VerdictResolver.resolve_verdict(result, score, confidence)` returns correct verdict for fixture results.
- [ ] Each verdict includes justification + evidence references + uncertainty.
- [ ] All 9 verdicts covered by fixtures (BUILD, REVIVE, MODERNIZE, REIMAGINE, EXTEND, PROTOTYPE, INVESTIGATE, PRESERVE, PASS).
- [ ] Negative verdicts (PASS) supported by evidence/rationale.
- [ ] Unit tests: 20+ tests covering all 9 verdicts, justification, uncertainty.
- [ ] Full test suite passes; ruff, mypy clean.

### B13.04 — Orchestrator Integration

**Scope:**
1. Update `AgentOrchestrator.investigate()`:
   - After merging BEFORELIFE/AFTERLIFE results, invoke scoring engine:
     - `score = OpportunityScorer().score_opportunity(merged_result)`
     - `confidence = ConfidenceEvaluator().evaluate_confidence(merged_result)`
     - `verdict = VerdictResolver().resolve_verdict(merged_result, score, confidence)`
   - Populate `merged_result.opportunity_score = score.weighted_total`.
   - Attach `score_breakdown`, `confidence_assessment`, `opportunity_verdict` to result.
   - Set top-level `verdict` and `confidence` fields to match the structured assessments.
2. **Note:** `InvestigationResult` schema already has `score_breakdown: ScoreBreakdown | None`, `confidence_assessment: ConfidenceAssessment | None`, `opportunity_verdict: OpportunityVerdict | None` fields (from P01 provisional contracts). No schema changes needed.
3. Create integration tests `tests/integration/test_scoring_integration.py`:
   - Test orchestrator invokes scoring for EXPLORE mode.
   - Test orchestrator invokes scoring for COMPARE mode.
   - Test BEFORELIFE-only result gets scored.
   - Test AFTERLIFE-only result gets scored.
   - Test partial results (one foundation failed) get scored.

**Acceptance Criteria:**
- [ ] `AgentOrchestrator.investigate()` populates `opportunity_score`, `score_breakdown`, `confidence_assessment`, `opportunity_verdict`.
- [ ] BEFORELIFE and AFTERLIFE results get scored consistently.
- [ ] Partial results (one foundation failed) get scored based on surviving evidence.
- [ ] Integration tests: 8+ tests covering all modes, partial results.
- [ ] Full test suite passes (450+ tests expected); ruff, mypy clean.

---

## 5. Final Integration Audit (B12+B13 Complete)

After B13.04 complete:
1. **No duplicate infrastructure**: Verify no new budget trackers, HTTP clients, or retry logic introduced.
2. **No cross-foundation imports**: `reexist.beforelife` and `reexist.afterlife` do not import each other or `reexist.scoring` directly.
3. **Budgets respected**: Model requests count against `max_requests` and `max_tokens`; orchestrator splits budgets correctly.
4. **Offline-first tests**: All 450+ tests pass without live model calls; `MockModelExecutor` covers all test paths.
5. **Documentation updated**: Update `ARCHITECTURE.md`, `ROADMAP.md` to mark B12/B13 complete; add B12/B13 handoff docs if needed.

---

## 6. Acceptance Gates

### B12 Acceptance Gate (Before B12 Commit)
- [ ] `pydantic-ai-slim` installed, `uv lock` succeeds.
- [ ] `create_pydantic_ai_model()` and `PydanticAIModelExecutor` implemented and tested.
- [ ] `TextClassificationStage` demonstrates model-assisted reasoning with sanitization and fallback.
- [ ] `CrossEvidenceSynthesizer` reconciles contradictory evidence for COMPARE mode.
- [ ] All B12 unit tests pass (25+ new tests expected).
- [ ] Full test suite passes (435+ tests); no live model calls in CI.
- [ ] `uv run --no-sync ruff check --fix` clean.
- [ ] `uv run --no-sync mypy src` clean.

### B13 Acceptance Gate (Before B13 Commit)
- [ ] `OpportunityScorer`, `ConfidenceEvaluator`, `VerdictResolver` implemented and tested.
- [ ] All 6 dimensions, 4 confidence levels, 9 verdicts covered by fixtures.
- [ ] Orchestrator invokes scoring for all modes; `InvestigationResult` schema extended.
- [ ] All B13 unit tests pass (47+ new tests expected).
- [ ] Integration tests verify scoring across all modes (8+ new tests).
- [ ] Full test suite passes (450+ tests); ruff, mypy clean.

---

## 7. Risk Mitigation

| Risk | Mitigation |
|---|---|
| `pydantic-ai-slim` version conflicts with Pydantic 2.14.4 | Pin compatible version; validate in test environment before committing. |
| HTTP routing through `SharedHttpTransport` breaks model execution | Mock HTTP transport in tests; validate request counting before live tests. |
| Scoring rubric weights need empirical calibration | Document weights as provisional (PRD §14); defer calibration to P08 evaluation. |
| Contradictory evidence synthesis introduces subjective logic | Use deterministic rules (evidence count, recency, source reliability); no model calls in synthesis. |
| Cross-foundation import boundary violation | Enforce via import audit in final integration gate; orchestrator only entry point for scoring. |

---

## 8. Out of Scope (Deferred)

- **Web extraction**: `trafilatura` integration deferred to future work.
- **Additional ecosystem coverage**: Non-Python manifest analysis deferred.
- **Dossier rendering**: B16 (separate phase).
- **Scoring weight calibration**: P08 (real-world evaluation).
- **AFTERLIFE factory wrapper**: AFTERLIFE integration work (Abhi-owned).
- **Cross-foundation budget unification**: Joint decision pending.

---

## 9. Commit Plan

| Phase | Commit Message | Expected Test Count |
|---|---|---|---|
| B12.01 | `feat(agent): add pydantic-ai model binding and executor` | 425+ |
| B12.02 | `feat(agent): add model-assisted reasoning stage with sanitization` | 435+ |
| B12.03 | `feat(agent): add COMPARE cross-evidence synthesis` | 443+ |
| B13.01 | `feat(scoring): add deterministic 6-dimension opportunity scorer` | 458+ |
| B13.02 | `feat(scoring): add 4-level confidence evaluator` | 470+ |
| B13.03 | `feat(scoring): add unified 9-verdict resolver` | 490+ |
| B13.04 | `feat(orchestrator): integrate scoring engine into investigation flow` | 498+ |

Each commit:
- Passes full test suite.
- Passes `ruff check --fix` and `mypy`.
- Includes focused unit tests for the phase.
- Preserves all existing functionality (no regressions).

---

## 10. Success Criteria

B12+B13 complete when:
1. All 7 commits merged to `feat/shared-agent` branch (no push/merge to main).
2. 498+ tests passing; zero live model calls in CI.
3. `AgentOrchestrator` routes investigations through BEFORELIFE/AFTERLIFE, invokes scoring, produces `InvestigationResult` with score/confidence/verdict.
4. COMPARE mode synthesizes cross-evidence contradictions.
5. All acceptance gates passed; ruff, mypy clean.
6. Documentation updated (`ARCHITECTURE.md`, `ROADMAP.md`, handoff docs).
7. No Abhi-owned files modified (`src/reexist/intelligence/github/`, AFTERLIFE internals).
8. No duplicate infrastructure; orchestrator-only entry point for scoring.

**Final state:** Clean committed `feat/shared-agent` branch ready for integration testing and eventual PR to `main`. No push or merge executed during this session.
