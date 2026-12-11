"""BEFORELIFE creation intelligence foundation for RE:EXIST.

Discovers unresolved developer problems, clusters and deduplicates reports,
validates demand, analyzes existing alternatives and competitive gaps,
runs adversarial validation, assesses technical feasibility, and scopes MVPs.

Owner: Developer B.
"""

from reexist.beforelife.adversarial import AdversarialValidationResult, AdversarialValidator
from reexist.beforelife.clustering import (
    ClusteredProblemGroup,
    ObservationDeduplicator,
    ProblemClusterer,
)
from reexist.beforelife.demand import DemandValidator
from reexist.beforelife.discovery import (
    BeforelifeDiscoveryService,
    DiscoveryBatchResult,
    DiscoveryCandidate,
    DiscoveryStrategyKind,
    HackerNewsForumAdapter,
    ObservationExtractor,
    ProblemObservation,
    StackExchangeForumAdapter,
)
from reexist.beforelife.feasibility import CreationFeasibilityAnalyzer, CreationFeasibilityResult
from reexist.beforelife.gaps import CompetitiveGapAnalyzer
from reexist.beforelife.intelligence import BeforelifeIntelligenceGateway
from reexist.beforelife.mvp import CreationRoadmapItem, MVPPlanner, MVPPlanningOutput
from reexist.beforelife.pipeline import (
    BeforelifeInvestigationCancelled,
    BeforelifeInvestigationOutput,
    BeforelifePipeline,
    open_beforelife_pipeline,
)
from reexist.beforelife.solutions import SolutionDiscoveryResult, SolutionDiscoveryService

__all__ = [
    "AdversarialValidationResult",
    "AdversarialValidator",
    "BeforelifeDiscoveryService",
    "BeforelifeIntelligenceGateway",
    "BeforelifeInvestigationCancelled",
    "BeforelifeInvestigationOutput",
    "BeforelifePipeline",
    "ClusteredProblemGroup",
    "CompetitiveGapAnalyzer",
    "CreationFeasibilityAnalyzer",
    "CreationFeasibilityResult",
    "CreationRoadmapItem",
    "DemandValidator",
    "DiscoveryBatchResult",
    "DiscoveryCandidate",
    "DiscoveryStrategyKind",
    "HackerNewsForumAdapter",
    "MVPPlanner",
    "MVPPlanningOutput",
    "ObservationDeduplicator",
    "ObservationExtractor",
    "ProblemClusterer",
    "ProblemObservation",
    "SolutionDiscoveryResult",
    "SolutionDiscoveryService",
    "StackExchangeForumAdapter",
    "open_beforelife_pipeline",
]
