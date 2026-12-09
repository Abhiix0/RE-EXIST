"""Core investigation request, assessment, error, and result contracts.

Status: Provisional foundation contracts (Phase 00).
"""

from uuid import uuid4

from pydantic import AnyUrl, AwareDatetime, Field, field_validator, model_validator

from reexist.models.enums import (
    ConfidenceLevel,
    ErrorSeverity,
    FeasibilityStatus,
    InvestigationMode,
    InvestigationStatus,
    MaintenanceStatus,
    RiskSeverity,
    UnifiedVerdict,
)
from reexist.models.evidence import EvidenceRecord, EvidenceReference, ReexistBaseModel, utc_now


class InvestigationBudget(ReexistBaseModel):
    """Resource bounds enforced on a single investigation run."""

    max_duration_seconds: int = Field(default=300, ge=1, le=3600)
    max_requests: int = Field(default=50, ge=1, le=1000)
    max_tokens: int = Field(default=100_000, ge=1000, le=2_000_000)
    max_candidates: int = Field(default=10, ge=1, le=100)
    allow_paid_providers: bool = Field(default=False)


class InvestigationRequest(ReexistBaseModel):
    """Input contract accepted by BEFORELIFE, AFTERLIFE, EXPLORE, and COMPARE."""

    request_id: str = Field(default_factory=lambda: str(uuid4()), min_length=1, max_length=128)
    mode: InvestigationMode
    objective: str = Field(min_length=3, max_length=2000)
    target_repository: str | None = Field(default=None, max_length=300)
    domain: str | None = Field(default=None, max_length=120)
    languages: list[str] = Field(default_factory=list)
    constraints: list[str] = Field(default_factory=list)
    budget: InvestigationBudget = Field(default_factory=InvestigationBudget)
    created_at: AwareDatetime = Field(default_factory=utc_now)

    @field_validator("languages", "constraints")
    @classmethod
    def _reject_blank_items(cls, items: list[str]) -> list[str]:
        cleaned = [item.strip() for item in items if item.strip()]
        if len(cleaned) != len(items):
            raise ValueError("List items must not be empty or whitespace-only.")
        return cleaned


class FeasibilityAssessment(ReexistBaseModel):
    """Technical, licensing, and effort feasibility with explicit unknowns."""

    status: FeasibilityStatus = FeasibilityStatus.UNKNOWN
    technical_summary: str = Field(min_length=1, max_length=2000)
    is_license_compatible: bool | None = Field(default=None)
    license_name: str | None = Field(default=None, max_length=120)
    blockers: list[str] = Field(default_factory=list)
    unknown_factors: list[str] = Field(default_factory=list)
    estimated_effort: str | None = Field(default=None, max_length=200)
    evidence_refs: list[EvidenceReference] = Field(default_factory=list)


class AlternativeSolution(ReexistBaseModel):
    """Existing maintained, dormant, or discontinued alternative."""

    name: str = Field(min_length=1, max_length=200)
    url: AnyUrl | None = Field(default=None)
    maintenance_status: MaintenanceStatus = MaintenanceStatus.UNKNOWN
    summary: str = Field(min_length=1, max_length=1000)
    strengths: list[str] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)
    evidence_refs: list[EvidenceReference] = Field(default_factory=list)


class Risk(ReexistBaseModel):
    """Identified technical, adoption, legal, or operational risk."""

    title: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1, max_length=1500)
    severity: RiskSeverity = RiskSeverity.UNKNOWN
    mitigation: str | None = Field(default=None, max_length=1000)
    is_blocker: bool = Field(default=False)
    evidence_refs: list[EvidenceReference] = Field(default_factory=list)


class InvestigationError(ReexistBaseModel):
    """Structured error captured without discarding valid partial findings."""

    code: str = Field(min_length=1, max_length=100)
    message: str = Field(min_length=1, max_length=1000)
    component: str = Field(min_length=1, max_length=100)
    severity: ErrorSeverity = ErrorSeverity.RECOVERABLE
    occurred_at: AwareDatetime = Field(default_factory=utc_now)
    retryable: bool = Field(default=False)
    details: dict[str, str] = Field(default_factory=dict)


class PartialResultInfo(ReexistBaseModel):
    """Metadata describing an incomplete or budget-bounded investigation."""

    is_partial: bool = Field(default=False)
    completed_stages: list[str] = Field(default_factory=list)
    incomplete_stages: list[str] = Field(default_factory=list)
    reason: str | None = Field(default=None, max_length=500)
    budget_exhausted: bool = Field(default=False)


class InvestigationResult(ReexistBaseModel):
    """Unified output contract produced by BEFORELIFE and AFTERLIFE workflows."""

    investigation_id: str = Field(
        default_factory=lambda: str(uuid4()),
        min_length=1,
        max_length=128,
    )
    request_id: str = Field(min_length=1, max_length=128)
    mode: InvestigationMode
    status: InvestigationStatus
    summary: str = Field(min_length=1, max_length=4000)
    verdict: UnifiedVerdict | None = Field(default=None)
    verdict_rationale: str | None = Field(default=None, max_length=2000)
    confidence: ConfidenceLevel = ConfidenceLevel.INSUFFICIENT
    opportunity_score: float | None = Field(default=None, ge=0.0, le=100.0)
    feasibility: FeasibilityAssessment | None = Field(default=None)
    alternatives: list[AlternativeSolution] = Field(default_factory=list)
    risks: list[Risk] = Field(default_factory=list)
    evidence: list[EvidenceRecord] = Field(default_factory=list)
    unknowns: list[str] = Field(default_factory=list)
    errors: list[InvestigationError] = Field(default_factory=list)
    partial_info: PartialResultInfo = Field(default_factory=PartialResultInfo)
    started_at: AwareDatetime = Field(default_factory=utc_now)
    completed_at: AwareDatetime | None = Field(default=None)

    @model_validator(mode="after")
    def _validate_state_consistency(self) -> "InvestigationResult":
        if self.completed_at is not None and self.completed_at < self.started_at:
            raise ValueError("completed_at cannot be earlier than started_at.")
        if self.status == InvestigationStatus.COMPLETED:
            if self.verdict is None:
                raise ValueError("Completed investigations must include a verdict.")
            if self.completed_at is None:
                raise ValueError("Completed investigations must include completed_at.")
        if self.status == InvestigationStatus.PARTIAL and not self.partial_info.is_partial:
            raise ValueError("Partial investigations must set partial_info.is_partial=True.")
        if self.status == InvestigationStatus.FAILED and not self.errors:
            raise ValueError("Failed investigations must record at least one InvestigationError.")
        return self
