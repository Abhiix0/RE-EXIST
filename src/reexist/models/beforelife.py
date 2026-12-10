"""Shared BEFORELIFE problem, demand, competitor, and MVP contracts."""

from uuid import uuid4

from pydantic import AwareDatetime, Field, field_validator

from reexist.models.assessments import AlternativeSolution, FeasibilityAssessment
from reexist.models.enums import ConfidenceLevel, ProblemSeverity
from reexist.models.evidence import EvidenceReference, ReexistBaseModel, SourceMetadata


def _reject_blank_strings(items: list[str]) -> list[str]:
    cleaned = [item.strip() for item in items if item.strip()]
    if len(cleaned) != len(items):
        raise ValueError("List items must not be empty or whitespace-only.")
    return cleaned


class ProblemStatement(ReexistBaseModel):
    """Single extracted developer frustration or unmet need from a public source."""

    problem_id: str = Field(default_factory=lambda: str(uuid4()), min_length=1, max_length=128)
    title: str = Field(min_length=3, max_length=250)
    description: str = Field(min_length=10, max_length=2500)
    affected_users: str | None = Field(default=None, max_length=300)
    domain: str | None = Field(default=None, max_length=120)
    severity: ProblemSeverity = ProblemSeverity.UNKNOWN
    reported_workaround: str | None = Field(default=None, max_length=1000)
    source_metadata: SourceMetadata | None = Field(default=None)
    evidence_refs: list[EvidenceReference] = Field(default_factory=list)


class ProblemCluster(ReexistBaseModel):
    """Semantically grouped problem reports with cross-source deduplication counts."""

    cluster_id: str = Field(default_factory=lambda: str(uuid4()), min_length=1, max_length=128)
    canonical_title: str = Field(min_length=3, max_length=250)
    summary: str = Field(min_length=10, max_length=3000)
    member_problem_ids: list[str] = Field(min_length=1)
    membership_confidences: dict[str, float] = Field(default_factory=dict)
    duplicate_count: int = Field(default=0, ge=0)
    independent_source_count: int = Field(ge=1)
    representative_evidence_refs: list[EvidenceReference] = Field(default_factory=list)

    @field_validator("member_problem_ids")
    @classmethod
    def _validate_member_ids(cls, items: list[str]) -> list[str]:
        return _reject_blank_strings(items)

    @field_validator("membership_confidences")
    @classmethod
    def _validate_membership_confidences(cls, scores: dict[str, float]) -> dict[str, float]:
        for problem_id, score in scores.items():
            if not (0.0 <= score <= 1.0):
                raise ValueError(
                    f"Membership confidence for {problem_id} must be between 0.0 and 1.0."
                )
        return scores


class DemandAssessment(ReexistBaseModel):
    """Evidence-backed demand validation separating signal from discussion noise."""

    cluster_id: str = Field(min_length=1, max_length=128)
    independent_reports: int = Field(ge=0)
    evidence_diversity_count: int = Field(ge=0)
    recency_summary: str = Field(min_length=1, max_length=500)
    latest_evidence_at: AwareDatetime | None = Field(default=None)
    severity: ProblemSeverity = ProblemSeverity.UNKNOWN
    workaround_prevalence: str | None = Field(default=None, max_length=500)
    is_unresolved: bool | None = Field(default=None)
    demand_signal_strength: ConfidenceLevel = ConfidenceLevel.INSUFFICIENT
    demand_rationale: str = Field(min_length=1, max_length=2000)
    supporting_evidence_refs: list[EvidenceReference] = Field(default_factory=list)
    contradictory_evidence_refs: list[EvidenceReference] = Field(default_factory=list)


class CompetitorAssessment(ReexistBaseModel):
    """Competitive landscape, defensible gaps, and adversarial counter-arguments."""

    solutions_evaluated: list[AlternativeSolution] = Field(default_factory=list)
    market_saturation_summary: str = Field(min_length=1, max_length=1500)
    defensible_gaps: list[str] = Field(default_factory=list)
    adoption_barriers: list[str] = Field(default_factory=list)
    adversarial_counter_arguments: list[str] = Field(default_factory=list)
    existing_solutions_sufficient: bool | None = Field(default=None)
    evidence_refs: list[EvidenceReference] = Field(default_factory=list)


class MVPPlan(ReexistBaseModel):
    """Minimal viable product scope, exclusions, stack, milestones, and risks."""

    problem_statement: str = Field(min_length=10, max_length=1500)
    target_users: list[str] = Field(min_length=1)
    core_functionality: list[str] = Field(min_length=1)
    non_goals: list[str] = Field(default_factory=list)
    suggested_stack: list[str] = Field(default_factory=list)
    architecture_overview: str = Field(min_length=10, max_length=2500)
    milestones: list[str] = Field(default_factory=list)
    estimated_complexity: str = Field(min_length=1, max_length=200)
    risks: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    acceptance_criteria: list[str] = Field(default_factory=list)
    future_improvements: list[str] = Field(default_factory=list)

    @field_validator(
        "target_users",
        "core_functionality",
        "non_goals",
        "suggested_stack",
        "milestones",
        "risks",
        "assumptions",
        "acceptance_criteria",
        "future_improvements",
    )
    @classmethod
    def _validate_string_lists(cls, items: list[str]) -> list[str]:
        return _reject_blank_strings(items)


class OpportunityAssessment(ReexistBaseModel):
    """Aggregate BEFORELIFE investigation assessment for a primary problem cluster."""

    opportunity_id: str = Field(default_factory=lambda: str(uuid4()), min_length=1, max_length=128)
    primary_cluster: ProblemCluster
    secondary_clusters: list[ProblemCluster] = Field(default_factory=list)
    demand: DemandAssessment
    competitors: CompetitorAssessment
    feasibility: FeasibilityAssessment | None = Field(default=None)
    mvp_plan: MVPPlan | None = Field(default=None)
    key_assumptions: list[str] = Field(default_factory=list)
