"""Minimal viable product (MVP) scoping and prioritized roadmap generation."""

from __future__ import annotations

from pydantic import Field

from reexist.models import (
    CompetitorAssessment,
    DemandAssessment,
    FeasibilityAssessment,
    InvestigationRequest,
    MVPPlan,
    ProblemCluster,
    ReexistBaseModel,
    Risk,
)


class CreationRoadmapItem(ReexistBaseModel):
    """Prioritized implementation milestone with dependencies and verification."""

    step: int = Field(ge=1)
    title: str = Field(min_length=3, max_length=200)
    dependencies: list[str] = Field(default_factory=list)
    expected_outcome: str = Field(min_length=5, max_length=400)
    verification_criteria: str = Field(min_length=5, max_length=400)


class MVPPlanningOutput(ReexistBaseModel):
    """Combined MVPPlan and prioritized implementation roadmap."""

    plan: MVPPlan
    roadmap: list[CreationRoadmapItem] = Field(default_factory=list)


class MVPPlanner:
    """Generates smallest-useful MVP scope and actionable creation roadmaps."""

    def build_plan(
        self,
        request: InvestigationRequest,
        cluster: ProblemCluster,
        demand: DemandAssessment,
        competitors: CompetitorAssessment,
        feasibility: FeasibilityAssessment,
        risks: list[Risk],
    ) -> MVPPlanningOutput:
        """Produce a bounded MVPPlan and prioritized roadmap."""
        target_users = [
            f"{lang} developers and maintainers" for lang in (request.languages or ["Python"])
        ]
        if request.domain:
            target_users.append(f"Teams working in {request.domain}")

        gap_focus = (
            competitors.defensible_gaps[0]
            if competitors.defensible_gaps
            else "Deterministic, zero-config resolution of the core workflow friction"
        )
        core_functionality = [
            f"Address core problem: {cluster.canonical_title[:160]}",
            f"Deliver primary differentiator: {gap_focus[:160]}",
            "Provide local-first CLI execution with structured JSON and readable output",
        ]
        non_goals = [
            "Hosted cloud dashboard or multi-tenant SaaS",
            "Autonomous code mutation or repository write operations",
            "Mandatory paid API or external database dependencies",
        ]
        suggested_stack = feasibility.required_technologies or ["Python 3.12+", "Pydantic v2"]

        roadmap = [
            CreationRoadmapItem(
                step=1,
                title="Core domain contracts and input validation",
                dependencies=[],
                expected_outcome="Validated configuration and strict input/output schemas.",
                verification_criteria="Unit tests verify schema validation and error handling.",
            ),
            CreationRoadmapItem(
                step=2,
                title="Deterministic analyzer and local execution engine",
                dependencies=["Step 1"],
                expected_outcome=(
                    f"Working core capability addressing: {cluster.canonical_title[:120]}."
                ),
                verification_criteria="Offline fixture tests pass across positive and edge cases.",
            ),
            CreationRoadmapItem(
                step=3,
                title="CLI entrypoint, reporting, and real-world evaluation",
                dependencies=["Step 2"],
                expected_outcome="End-to-end CLI command producing JSON and text summaries.",
                verification_criteria=(
                    "Integration tests and quality gates (ruff, mypy, pytest) pass."
                ),
            ),
        ]

        plan = MVPPlan(
            problem_statement=cluster.summary[:1500],
            target_users=target_users,
            core_functionality=core_functionality,
            non_goals=non_goals,
            suggested_stack=suggested_stack,
            architecture_overview=(
                "Local-first modular Python CLI package separating typed contracts, "
                "deterministic analysis, and output formatting."
            ),
            milestones=[f"M{item.step}: {item.title}" for item in roadmap],
            estimated_complexity=feasibility.estimated_effort or "1-3 weeks (bounded MVP)",
            risks=[r.title for r in risks] or ["Unverified user switching willingness"],
            assumptions=[
                "Target users can run Python 3.12+ locally.",
                "Core workflow can be solved without mandatory paid services.",
            ],
            acceptance_criteria=[item.verification_criteria for item in roadmap],
            future_improvements=[
                "Optional ecosystem integrations after MVP validation",
                "Expanded multi-language support if demand warrants",
            ],
        )
        return MVPPlanningOutput(plan=plan, roadmap=roadmap)
