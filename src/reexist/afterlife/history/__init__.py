"""AFTERLIFE historical archaeology package."""

from reexist.afterlife.history.lifecycle import (
    LifecycleExtract,
    LifecycleStatementKind,
    ProjectLifecycleSummary,
    extract_project_lifecycle,
)
from reexist.afterlife.history.service import (
    HistoricalArchaeologyService,
    HistoricalAssessment,
)
from reexist.afterlife.history.successors import (
    ForkCandidate,
    ForkClassification,
    SuccessorAnalysis,
    analyze_forks_and_successors,
)
from reexist.afterlife.history.timeline import (
    RepositoryTimeline,
    TimelineEvent,
    TimelineEventKind,
    build_repository_timeline,
)

__all__ = [
    "ForkCandidate",
    "ForkClassification",
    "HistoricalArchaeologyService",
    "HistoricalAssessment",
    "LifecycleExtract",
    "LifecycleStatementKind",
    "ProjectLifecycleSummary",
    "RepositoryTimeline",
    "SuccessorAnalysis",
    "TimelineEvent",
    "TimelineEventKind",
    "analyze_forks_and_successors",
    "build_repository_timeline",
    "extract_project_lifecycle",
]
