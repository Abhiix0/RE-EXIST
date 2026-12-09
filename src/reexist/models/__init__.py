"""Shared Pydantic v2 data contracts for RE:EXIST.

These contracts define the provider-independent boundary shared by
BEFORELIFE, AFTERLIFE, the single reasoning agent, scoring, memory,
and dossier generation. They are provisional until approved by both
developers.
"""

from reexist.models.enums import (
    ClaimEpistemicStatus,
    ConfidenceLevel,
    ErrorSeverity,
    EvidenceReliability,
    FeasibilityStatus,
    InvestigationMode,
    InvestigationStatus,
    MaintenanceStatus,
    RiskSeverity,
    SourceType,
    UnifiedVerdict,
)
from reexist.models.evidence import (
    EvidenceRecord,
    EvidenceReference,
    ReexistBaseModel,
    utc_now,
)
from reexist.models.investigation import (
    AlternativeSolution,
    FeasibilityAssessment,
    InvestigationBudget,
    InvestigationError,
    InvestigationRequest,
    InvestigationResult,
    PartialResultInfo,
    Risk,
)

__all__ = [
    "AlternativeSolution",
    "ClaimEpistemicStatus",
    "ConfidenceLevel",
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
    "MaintenanceStatus",
    "PartialResultInfo",
    "ReexistBaseModel",
    "Risk",
    "RiskSeverity",
    "SourceType",
    "UnifiedVerdict",
    "utc_now",
]

