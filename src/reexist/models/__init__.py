"""Shared Pydantic v2 data contracts for RE:EXIST.

These contracts define the provider-independent boundary shared by
BEFORELIFE, AFTERLIFE, the single reasoning agent, scoring, memory,
and dossier generation.
"""

from reexist.models.assessments import (
    DEFAULT_SCORE_WEIGHTS,
    AlternativeSolution,
    ConfidenceAssessment,
    FeasibilityAssessment,
    OpportunityVerdict,
    ScoreBreakdown,
)
from reexist.models.beforelife import (
    CompetitorAssessment,
    DemandAssessment,
    MVPPlan,
    OpportunityAssessment,
    ProblemCluster,
    ProblemStatement,
)
from reexist.models.enums import (
    ClaimEpistemicStatus,
    ConfidenceLevel,
    ErrorSeverity,
    EvidenceReliability,
    FeasibilityStatus,
    InvestigationMode,
    InvestigationStatus,
    MaintenanceStatus,
    ProblemSeverity,
    RiskSeverity,
    ScoreDimension,
    SolutionType,
    SourceType,
    UnifiedVerdict,
)
from reexist.models.evidence import (
    EvidenceRecord,
    EvidenceReference,
    ReexistBaseModel,
    SourceMetadata,
    utc_now,
)
from reexist.models.investigation import (
    ComparisonSynthesis,
    InvestigationBudget,
    InvestigationError,
    InvestigationRequest,
    InvestigationResult,
    PartialResultInfo,
    Risk,
)

__all__ = [
    "DEFAULT_SCORE_WEIGHTS",
    "AlternativeSolution",
    "ClaimEpistemicStatus",
    "ComparisonSynthesis",
    "CompetitorAssessment",
    "ConfidenceAssessment",
    "ConfidenceLevel",
    "DemandAssessment",
    "ErrorSeverity",
    "EvidenceRecord",
    "EvidenceReference",
    "EvidenceReliability",
    "FeasibilityAssessment",
    "FeasibilityStatus",
    "InvestigationBudget",
    "InvestigationError",
    "InvestigationMode",
    "InvestigationRequest",
    "InvestigationResult",
    "InvestigationStatus",
    "MVPPlan",
    "MaintenanceStatus",
    "OpportunityAssessment",
    "OpportunityVerdict",
    "PartialResultInfo",
    "ProblemCluster",
    "ProblemSeverity",
    "ProblemStatement",
    "ReexistBaseModel",
    "Risk",
    "RiskSeverity",
    "ScoreBreakdown",
    "ScoreDimension",
    "SolutionType",
    "SourceMetadata",
    "SourceType",
    "UnifiedVerdict",
    "utc_now",
]
