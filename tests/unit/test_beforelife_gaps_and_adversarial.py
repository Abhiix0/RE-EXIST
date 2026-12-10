"""Unit tests for competitive gap analysis and adversarial validation."""

from __future__ import annotations

import pytest
from pydantic import AnyHttpUrl

from reexist.beforelife.adversarial import AdversarialValidator
from reexist.beforelife.gaps import CompetitiveGapAnalyzer
from reexist.models import (
    AlternativeSolution,
    ConfidenceLevel,
    DemandAssessment,
    FeasibilityAssessment,
    FeasibilityStatus,
    MaintenanceStatus,
    ProblemCluster,
    SolutionType,
    UnifiedVerdict,
)
from reexist.tools.research import DDGSWebSearchProvider, SearchRequest


def _cluster_and_demand(
    *,
    reports: int = 3,
    strength: ConfidenceLevel = ConfidenceLevel.HIGH,
    is_unresolved: bool | None = True,
) -> tuple[ProblemCluster, DemandAssessment]:
    cluster = ProblemCluster(
        cluster_id="cl-gap-1",
        canonical_title="Deterministic Python lockfile parity check",
        summary="Cross-platform lockfile verification pain point.",
        member_problem_ids=["p-1"],
        independent_source_count=max(1, reports),
    )
    demand = DemandAssessment(
        cluster_id="cl-gap-1",
        independent_reports=reports,
        evidence_diversity_count=2 if reports >= 2 else 1,
        recency_summary="Recent reports",
        is_unresolved=is_unresolved,
        demand_signal_strength=strength,
        demand_rationale="Observed developer complaints.",
    )
    return cluster, demand


@pytest.mark.unit
def test_gap_analyzer_does_not_invent_gaps_and_detects_adequate_solution() -> None:
    """Active free solution with no observed gaps marks existing_solutions_sufficient=True."""
    cluster, demand = _cluster_and_demand()
    active_free = AlternativeSolution(
        name="org/parity-cli",
        url=AnyHttpUrl("https://github.com/org/parity-cli"),
        maintenance_status=MaintenanceStatus.ACTIVE,
        solution_type=SolutionType.CLI_TOOL,
        summary="Actively maintained CLI tool.",
        strengths=["Cross-platform"],
        gaps=[],
    )
    comp = CompetitiveGapAnalyzer().analyze(cluster, demand, [active_free])
    assert comp.existing_solutions_sufficient is True
    assert comp.defensible_gaps == []

    # Empty solutions -> None (unknown), never fabricated gaps
    empty_comp = CompetitiveGapAnalyzer().analyze(cluster, demand, [])
    assert empty_comp.existing_solutions_sufficient is None
    assert empty_comp.defensible_gaps == []


@pytest.mark.unit
async def test_adversarial_validator_rejects_adequate_alternative_and_infeasible_cost() -> None:
    """AdversarialValidator recommends PASS on adequate solutions or infeasible blockers."""
    cluster, demand = _cluster_and_demand()
    active_free = AlternativeSolution(
        name="org/parity-cli",
        url=AnyHttpUrl("https://github.com/org/parity-cli"),
        maintenance_status=MaintenanceStatus.ACTIVE,
        solution_type=SolutionType.CLI_TOOL,
        summary="Actively maintained CLI tool.",
    )
    comp = CompetitiveGapAnalyzer().analyze(cluster, demand, [active_free])

    def adv_search(req: SearchRequest) -> list[dict[str, object]]:
        return [
            {
                "title": "Python 3.13 native lockfile check built-in",
                "href": "https://docs.python.org/3/whatsnew",
                "body": "Built-in parity check already solved in standard tooling.",
            }
        ]

    validator = AdversarialValidator(web_search=DDGSWebSearchProvider(search_fn=adv_search))
    res = await validator.validate(
        "Python lockfile parity",
        investigation_id="inv-adv-1",
        demand=demand,
        competitors=comp,
        feasibility=FeasibilityAssessment(
            status=FeasibilityStatus.FEASIBLE,
            technical_summary="Requires paid API",
            estimated_monthly_cost_usd=29.0,
        ),
        zero_cost_required=True,
    )

    assert res.should_reject is True
    assert res.recommended_verdict == UnifiedVerdict.PASS
    assert len(res.contradictory_evidence) == 1
    assert any("zero-mandatory-cost" in r for r in res.rejection_reasons)
