# AFTERLIFE Agent Integration Handoff (A13.03)

> **Integration Status:** AFTERLIFE standalone services and `AfterlifeToolset` are complete and verified. Shared `reexist.agent` orchestration and `reexist.scoring` remain owned by Developer B and are **pending joint integration**.

## Public Entry Points

Import from `reexist.afterlife`:
- `AfterlifeToolset(github_client, pypi_client=None, osv_client=None, depsdev_client=None, web_provider=None)`
  - `discover_repositories(DiscoveryRequest) -> DiscoveryResult`
  - `assess_maintenance(full_name) -> DormancyAssessment`
  - `investigate_history(full_name, investigation_id=...) -> HistoricalAssessment`
  - `assess_surviving_demand(full_name, investigation_id=..., pypi_package=None) -> DemandAssessment`
  - `inspect_technical_archaeology(full_name, investigation_id=...) -> TechnicalArchaeologyAssessment`
  - `assess_recovery_feasibility(full_name, investigation_id=...) -> RecoveryAssessment`
  - `run_afterlife_investigation(InvestigationRequest) -> InvestigationResult`
- `AfterlifePipeline` (detailed `AfterlifeInvestigationOutput` + shared `InvestigationResult`)

## Shared Contract Semantics

- **Scores & Confidence**: `InvestigationResult.opportunity_score` is left `None` and `confidence` is left `ConfidenceLevel.INSUFFICIENT` by AFTERLIFE's adapter so `reexist.scoring` and `reexist.agent` remain the single source of truth for global scoring.
- **Partial Results & Budgets**: `ExecutionBudgetCoordinator` enforces `InvestigationBudget` across stages; partial findings and `EvidenceRecord`s are preserved alongside `InvestigationError`s.
- **Web Research Extension**: Implement `WebResearchDemandProvider.find_demand_signals(...)` and pass it into `AfterlifeToolset` / `SurvivingDemandService` when BEFORELIFE's web research provider is ready.

## Joint Decisions Required

1. Lock provisional `reexist.models` contracts (Phase P01).
2. Calibrate `DormancyThresholds` against shared evaluation benchmarks.
3. Connect `AfterlifeToolset` into `reexist.agent` and `reexist.scoring` for `EXPLORE` and `COMPARE` modes.

