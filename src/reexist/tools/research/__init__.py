"""Typed web research contracts and provider interfaces for RE:EXIST."""

from reexist.tools.research.contracts import (
    ContentExtractor,
    ExtractedContent,
    ProviderAvailability,
    ProviderAvailabilityStatus,
    ResearchDiagnostic,
    SearchHit,
    SearchRequest,
    SearchResult,
    WebPageDocument,
    WebRetriever,
    WebSearchProvider,
)
from reexist.tools.research.retrieval import (
    PublicWebRetriever,
    WebRetrievalError,
    validate_public_web_url,
)
from reexist.tools.research.search import DDGSWebSearchProvider

__all__ = [
    "ContentExtractor",
    "DDGSWebSearchProvider",
    "ExtractedContent",
    "ProviderAvailability",
    "ProviderAvailabilityStatus",
    "PublicWebRetriever",
    "ResearchDiagnostic",
    "SearchHit",
    "SearchRequest",
    "SearchResult",
    "WebPageDocument",
    "WebRetrievalError",
    "WebRetriever",
    "WebSearchProvider",
    "validate_public_web_url",
]
