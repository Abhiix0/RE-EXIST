"""AFTERLIFE repository discovery package."""

from reexist.afterlife.discovery.collector import collect_candidates
from reexist.afterlife.discovery.models import (
    CandidateProvenance,
    DiscoveryCandidate,
    DiscoveryDiagnostics,
    DiscoveryRequest,
    DiscoveryResult,
    FilterEvaluation,
    FilterOutcome,
    RepositoryFilter,
    SearchStrategy,
    SearchStrategyKind,
)
from reexist.afterlife.discovery.prioritizer import (
    evaluate_candidate_filters,
    filter_and_prioritize_candidates,
    score_candidate_priority,
)
from reexist.afterlife.discovery.service import RepositoryDiscoveryService
from reexist.afterlife.discovery.strategies import (
    build_search_strategies,
    sanitize_search_term,
)

__all__ = [
    "CandidateProvenance",
    "DiscoveryCandidate",
    "DiscoveryDiagnostics",
    "DiscoveryRequest",
    "DiscoveryResult",
    "FilterEvaluation",
    "FilterOutcome",
    "RepositoryDiscoveryService",
    "RepositoryFilter",
    "SearchStrategy",
    "SearchStrategyKind",
    "build_search_strategies",
    "collect_candidates",
    "evaluate_candidate_filters",
    "filter_and_prioritize_candidates",
    "sanitize_search_term",
    "score_candidate_priority",
]
