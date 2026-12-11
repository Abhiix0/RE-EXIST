"""Unit tests for BEFORELIFE creation feasibility and MVP planning."""

from __future__ import annotations

import pytest

from reexist.beforelife.feasibility import CreationFeasibilityAnalyzer
from reexist.beforelife.mvp import MVPPlanner
from reexist.models import (
    CompetitorAssessment,
    ConfidenceLevel,
    DemandAssessment,
    FeasibilityStatus,
    InvestigationBudget,
    InvestigationMode,
    InvestigationRequest,
    ProblemCluster,
)


def _sample_inputs(objective: str = "Local Python lockfile parity CLI"):
    req = InvestigationRequest(
        mode=InvestigationMode.BEFORELIFE,
        objective=objective,
        domain="devtools",
        languages=["python"],
        constraints=["no paid infrastructure"],
        budget=InvestigationBudget(allow_paid_providers=False),
    )
    cluster = ProblemCluster(
        cluster_id="cl-mvp-1",
        canonical_title="Deterministic Python lockfile parity check",
        summary="Developers need fast local verification of lockfile and Python parity.",
        member_problem_ids=["p-1", "p-2"],
        independent_source_count=2,
    )
    demand = DemandAssessment(
        cluster_id="cl-mvp-1",
        independent_reports=2,
        evidence_diversity_count=2,
        recency_summary="2 recent reports",
        demand_signal_strength=ConfidenceLevel.MODERATE,
        demand_rationale="Clear developer demand.",
    )
    comp = CompetitorAssessment(
        market_saturation_summary="No lightweight CLI covers this.",
        defensible_gaps=["Zero-config cross-platform lockfile parity"],
        existing_solutions_sufficient=False,
    )
    return req, cluster, demand, comp


@pytest.mark.unit
def test_feasibility_and_mvp_planner_produce_bounded_local_plan() -> None:
    """FeasibilityAnalyzer and MVPPlanner produce effort ranges and minimal scope."""
    req, cluster, demand, comp = _sample_inputs()
    feas = CreationFeasibilityAnalyzer().assess(req, cluster, demand, comp)

    assert feas.assessment.status in {
        FeasibilityStatus.FEASIBLE,
        FeasibilityStatus.CONDITIONALLY_FEASIBLE,
    }
    assert feas.assessment.estimated_monthly_cost_usd == 0.0
    assert feas.assessment.estimated_effort is not None

    mvp_out = MVPPlanner().build_plan(req, cluster, demand, comp, feas.assessment, feas.risks)
    assert len(mvp_out.plan.non_goals) >= 2
    assert len(mvp_out.roadmap) == 3
    assert mvp_out.roadmap[0].step == 1


@pytest.mark.unit
def test_feasibility_flags_paid_infra_blocker_when_zero_cost_enforced() -> None:
    """Paid infrastructure requirements trigger INFEASIBLE blocker under zero-cost budget."""
    req, cluster, demand, comp = _sample_inputs(
        "Build distributed GPU cluster monitor via paid API"
    )
    feas = CreationFeasibilityAnalyzer().assess(req, cluster, demand, comp)

    assert feas.assessment.status == FeasibilityStatus.INFEASIBLE
    assert len(feas.assessment.blockers) >= 1
    assert any(r.is_blocker for r in feas.risks)
