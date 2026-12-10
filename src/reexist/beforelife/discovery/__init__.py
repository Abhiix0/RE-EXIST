"""Problem discovery contracts and strategies for BEFORELIFE."""

from reexist.beforelife.discovery.models import (
    DiscoveryBatchResult,
    DiscoveryCandidate,
    DiscoveryStrategyKind,
    ProblemObservation,
)
from reexist.beforelife.discovery.strategies import (
    BeforelifeDiscoveryService,
    HackerNewsForumAdapter,
    StackExchangeForumAdapter,
)

__all__ = [
    "BeforelifeDiscoveryService",
    "DiscoveryBatchResult",
    "DiscoveryCandidate",
    "DiscoveryStrategyKind",
    "HackerNewsForumAdapter",
    "ProblemObservation",
    "StackExchangeForumAdapter",
]
