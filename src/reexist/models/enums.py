"""Shared enumerations for RE:EXIST investigation contracts.

Status: Provisional foundation contracts (Phase 00).
"""

from enum import StrEnum


class InvestigationMode(StrEnum):
    """Supported operating modes for the single reasoning agent."""

    BEFORELIFE = "beforelife"
    AFTERLIFE = "afterlife"
    EXPLORE = "explore"
    COMPARE = "compare"


class InvestigationStatus(StrEnum):
    """Lifecycle status of an investigation run."""

    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    PARTIAL = "partial"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ConfidenceLevel(StrEnum):
    """Epistemic confidence in the investigation's conclusions."""

    HIGH = "high"
    MODERATE = "moderate"
    LOW = "low"
    INSUFFICIENT = "insufficient"


class UnifiedVerdict(StrEnum):
    """Unified strategic recommendations across creation and revival."""

    BUILD = "build"
    REVIVE = "revive"
    MODERNIZE = "modernize"
    REIMAGINE = "reimagine"
    EXTEND = "extend"
    PROTOTYPE = "prototype"
    INVESTIGATE = "investigate"
    PRESERVE = "preserve"
    PASS = "pass"


class SourceType(StrEnum):
    """Origin category for collected evidence."""

    GITHUB_REPO = "github_repo"
    GITHUB_ISSUE = "github_issue"
    GITHUB_DISCUSSION = "github_discussion"
    GITHUB_PR = "github_pr"
    PYPI_PACKAGE = "pypi_package"
    DEPS_DEV = "deps_dev"
    OSV_ADVISORY = "osv_advisory"
    DOCUMENTATION = "documentation"
    FORUM = "forum"
    BLOG_OR_ARTICLE = "blog_or_article"
    WEB_PAGE = "web_page"
    LOCAL_FILE = "local_file"
    USER_INPUT = "user_input"
    OTHER = "other"


class ClaimEpistemicStatus(StrEnum):
    """Distinguishes verified observations from inferences and missing data."""

    VERIFIED_OBSERVATION = "verified_observation"
    REASONABLE_INFERENCE = "reasonable_inference"
    USER_PROVIDED = "user_provided"
    UNVERIFIED_ASSUMPTION = "unverified_assumption"
    MISSING_INFORMATION = "missing_information"


class EvidenceReliability(StrEnum):
    """Assessed reliability of an evidence source."""

    HIGH = "high"
    MODERATE = "moderate"
    LOW = "low"
    UNKNOWN = "unknown"


class FeasibilityStatus(StrEnum):
    """Technical and practical feasibility, keeping unknown distinct from infeasible."""

    FEASIBLE = "feasible"
    CONDITIONALLY_FEASIBLE = "conditionally_feasible"
    INFEASIBLE = "infeasible"
    UNKNOWN = "unknown"


class MaintenanceStatus(StrEnum):
    """Observed maintenance state of a repository or alternative solution."""

    ACTIVE = "active"
    LOW_ACTIVITY = "low_activity"
    STABLE_COMPLETE = "stable_complete"
    POTENTIALLY_DORMANT = "potentially_dormant"
    DISCONTINUED = "discontinued"
    ARCHIVED = "archived"
    UNKNOWN = "unknown"


class RiskSeverity(StrEnum):
    """Severity level for an identified risk."""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    UNKNOWN = "unknown"


class ErrorSeverity(StrEnum):
    """Severity level for structured investigation errors."""

    WARNING = "warning"
    RECOVERABLE = "recoverable"
    FATAL = "fatal"


class ProblemSeverity(StrEnum):
    """Standardized user-impact severity for discovered problems and demand."""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    UNKNOWN = "unknown"


class SolutionType(StrEnum):
    """Category of an existing commercial, open-source, or manual solution."""

    COMMERCIAL_SAAS = "commercial_saas"
    OPEN_SOURCE = "open_source"
    LIBRARY_OR_FRAMEWORK = "library_or_framework"
    CLI_TOOL = "cli_tool"
    MANUAL_WORKAROUND = "manual_workaround"
    UNKNOWN = "unknown"


class ScoreDimension(StrEnum):
    """Deterministic PRD Section 14 opportunity scoring dimensions."""

    DEMAND_EVIDENCE = "demand_evidence"
    UNMET_NEED = "unmet_need"
    TECHNICAL_FEASIBILITY = "technical_feasibility"
    COMPETITIVE_DIFFERENTIATION = "competitive_differentiation"
    EFFORT_FEASIBILITY = "effort_feasibility"
    LONG_TERM_USEFULNESS = "long_term_usefulness"
