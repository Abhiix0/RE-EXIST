"""Problem evidence deduplication and explainable clustering for BEFORELIFE."""

from reexist.beforelife.clustering.clusterer import ClusteredProblemGroup, ProblemClusterer
from reexist.beforelife.clustering.deduplicator import (
    DeduplicationResult,
    ObservationDeduplicator,
    canonicalize_url,
    content_fingerprint,
    normalize_tokens,
)

__all__ = [
    "ClusteredProblemGroup",
    "DeduplicationResult",
    "ObservationDeduplicator",
    "ProblemClusterer",
    "canonicalize_url",
    "content_fingerprint",
    "normalize_tokens",
]
