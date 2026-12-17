"""Shared assessment, scoring, confidence, and verdict contracts for RE:EXIST."""

from pydantic import AnyUrl, Field, field_validator, model_validator

from reexist.models.enums import (
    ConfidenceLevel,
    FeasibilityStatus,
    MaintenanceStatus,
    ScoreDimension,
    SolutionType,
    UnifiedVerdict,
)
from reexist.models.evidence import EvidenceReference, ReexistBaseModel

DEFAULT_SCORE_WEIGHTS: dict[ScoreDimension, float] = {
    ScoreDimension.DEMAND_EVIDENCE: 0.25,
    ScoreDimension.UNMET_NEED: 0.20,
    ScoreDimension.TECHNICAL_FEASIBILITY: 0.20,
    ScoreDimension.COMPETITIVE_DIFFERENTIATION: 0.15,
    ScoreDimension.EFFORT_FEASIBILITY: 0.10,
    ScoreDimension.LONG_TERM_USEFULNESS: 0.10,
}


class FeasibilityAssessment(ReexistBaseModel):
    """Technical, licensing, and effort feasibility with explicit unknowns."""

    status: FeasibilityStatus = FeasibilityStatus.UNKNOWN
    technical_summary: str = Field(min_length=1, max_length=2000)
    is_license_compatible: bool | None = Field(default=None)
    license_name: str | None = Field(default=None, max_length=120)
    blockers: list[str] = Field(default_factory=list)
    unknown_factors: list[str] = Field(default_factory=list)
    estimated_effort: str | None = Field(default=None, max_length=200)
    required_technologies: list[str] = Field(default_factory=list)
    security_considerations: list[str] = Field(default_factory=list)
    estimated_monthly_cost_usd: float | None = Field(default=None, ge=0.0)
    evidence_refs: list[EvidenceReference] = Field(default_factory=list)


class AlternativeSolution(ReexistBaseModel):
    """Existing maintained, dormant, or discontinued alternative."""

    name: str = Field(min_length=1, max_length=200)
    url: AnyUrl | None = Field(default=None)
    maintenance_status: MaintenanceStatus = MaintenanceStatus.UNKNOWN
    solution_type: SolutionType = SolutionType.UNKNOWN
    pricing_summary: str | None = Field(default=None, max_length=300)
    summary: str = Field(min_length=1, max_length=1000)
    strengths: list[str] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)
    evidence_refs: list[EvidenceReference] = Field(default_factory=list)


class ScoreBreakdown(ReexistBaseModel):
    """Deterministic, explainable rubric scores across PRD Section 14 dimensions."""

    demand_evidence_score: float | None = Field(default=None, ge=0.0, le=100.0)
    unmet_need_score: float | None = Field(default=None, ge=0.0, le=100.0)
    technical_feasibility_score: float | None = Field(default=None, ge=0.0, le=100.0)
    competitive_differentiation_score: float | None = Field(default=None, ge=0.0, le=100.0)
    effort_feasibility_score: float | None = Field(default=None, ge=0.0, le=100.0)
    long_term_usefulness_score: float | None = Field(default=None, ge=0.0, le=100.0)
    weights: dict[ScoreDimension, float] = Field(
        default_factory=lambda: dict(DEFAULT_SCORE_WEIGHTS)
    )
    weighted_total: float | None = Field(default=None, ge=0.0, le=100.0)
    missing_dimensions: list[ScoreDimension] = Field(default_factory=list)
    dimension_rationales: dict[ScoreDimension, str] = Field(default_factory=dict)

    @field_validator("weights")
    @classmethod
    def _validate_weights_range(
        cls, weights: dict[ScoreDimension, float]
    ) -> dict[ScoreDimension, float]:
        for dim, weight in weights.items():
            if not (0.0 <= weight <= 1.0):
                raise ValueError(f"Weight for {dim} must be between 0.0 and 1.0.")
        return weights

    @model_validator(mode="after")
    def _validate_weights_sum(self) -> "ScoreBreakdown":
        total = sum(self.weights.values())
        if abs(total - 1.0) > 1e-6:
            raise ValueError(f"Score weights must sum to 1.0 (got {total:.6f}).")
        return self


class ConfidenceAssessment(ReexistBaseModel):
    """Epistemic confidence modeled independently from opportunity suitability."""

    level: ConfidenceLevel = ConfidenceLevel.INSUFFICIENT
    source_reliability_summary: str = Field(min_length=1, max_length=500)
    independent_evidence_count: int = Field(ge=0)
    contradiction_count: int = Field(default=0, ge=0)
    missing_information: list[str] = Field(default_factory=list)
    rationale: str = Field(min_length=1, max_length=1500)


class OpportunityVerdict(ReexistBaseModel):
    """Unified strategic verdict with supporting evidence and unresolved uncertainty."""

    verdict: UnifiedVerdict
    rationale: str = Field(min_length=10, max_length=2500)
    confidence: ConfidenceLevel
    key_evidence_refs: list[EvidenceReference] = Field(default_factory=list)
    unresolved_uncertainties: list[str] = Field(default_factory=list)
    eligibility_gate_passed: bool = Field(default=True)
    rejected_strategies: dict[UnifiedVerdict, str] = Field(default_factory=dict)
    counterevidence_refs: list[EvidenceReference] = Field(default_factory=list)
    validation_steps: list[str] = Field(default_factory=list)
