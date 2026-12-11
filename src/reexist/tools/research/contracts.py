"""Typed web research provider contracts and protocols for RE:EXIST."""

from __future__ import annotations

from enum import StrEnum
from typing import Protocol, runtime_checkable

from pydantic import AnyHttpUrl, AwareDatetime, Field

from reexist.models import (
    InvestigationError,
    PartialResultInfo,
    ReexistBaseModel,
    utc_now,
)


class ProviderAvailabilityStatus(StrEnum):
    """Availability state of a web research provider."""

    AVAILABLE = "available"
    DEGRADED = "degraded"
    DISABLED = "disabled"
    UNAVAILABLE = "unavailable"


class ProviderAvailability(ReexistBaseModel):
    """Explicit provider capability and readiness status."""

    provider_name: str = Field(min_length=1, max_length=100)
    status: ProviderAvailabilityStatus
    reason: str | None = Field(default=None, max_length=500)
    requires_credentials: bool = Field(default=False)
    supports_exact_http_accounting: bool = Field(default=True)


class ResearchDiagnostic(ReexistBaseModel):
    """Structured diagnostic emitted during search, retrieval, or extraction."""

    provider_name: str = Field(min_length=1, max_length=100)
    stage: str = Field(min_length=1, max_length=60)
    message: str = Field(min_length=1, max_length=1000)
    url: AnyHttpUrl | None = Field(default=None)
    recorded_at: AwareDatetime = Field(default_factory=utc_now)


class SearchRequest(ReexistBaseModel):
    """Bounded web search query specification."""

    query: str = Field(min_length=1, max_length=400)
    max_results: int = Field(default=10, ge=1, le=50)
    timeout_seconds: float = Field(default=15.0, gt=0.0, le=60.0)
    region: str = Field(default="wt-wt", min_length=2, max_length=20)


class SearchHit(ReexistBaseModel):
    """Single normalized web search hit."""

    title: str = Field(min_length=1, max_length=500)
    url: AnyHttpUrl
    snippet: str = Field(default="", max_length=2000)
    rank: int = Field(ge=1)
    source_provider: str = Field(min_length=1, max_length=100)
    retrieved_at: AwareDatetime = Field(default_factory=utc_now)


class SearchResult(ReexistBaseModel):
    """Bounded search response preserving diagnostics, errors, and partial state."""

    query: str = Field(min_length=1, max_length=400)
    provider_name: str = Field(min_length=1, max_length=100)
    hits: list[SearchHit] = Field(default_factory=list)
    availability: ProviderAvailability
    diagnostics: list[ResearchDiagnostic] = Field(default_factory=list)
    errors: list[InvestigationError] = Field(default_factory=list)
    partial_info: PartialResultInfo = Field(default_factory=PartialResultInfo)
    exact_http_accounting: bool = Field(default=True)
    retrieved_at: AwareDatetime = Field(default_factory=utc_now)


class WebPageDocument(ReexistBaseModel):
    """Raw bounded public webpage payload retrieved over SharedHttpTransport."""

    requested_url: AnyHttpUrl
    final_url: AnyHttpUrl
    status_code: int = Field(ge=100, le=599)
    content_type: str = Field(min_length=1, max_length=200)
    charset: str = Field(default="utf-8", min_length=1, max_length=40)
    body_text: str = Field(max_length=2_000_000)
    byte_length: int = Field(ge=0)
    truncated: bool = Field(default=False)
    retrieved_at: AwareDatetime = Field(default_factory=utc_now)


class ExtractedContent(ReexistBaseModel):
    """Structured untrusted text and metadata extracted from a webpage."""

    source_url: AnyHttpUrl
    title: str | None = Field(default=None, max_length=500)
    author: str | None = Field(default=None, max_length=200)
    published_at: AwareDatetime | None = Field(default=None)
    retrieved_at: AwareDatetime = Field(default_factory=utc_now)
    text: str = Field(default="", max_length=200_000)
    language: str | None = Field(default=None, max_length=20)
    extractor: str = Field(min_length=1, max_length=60)
    truncated: bool = Field(default=False)
    diagnostics: list[ResearchDiagnostic] = Field(default_factory=list)


@runtime_checkable
class WebSearchProvider(Protocol):
    """Protocol for replaceable bounded web search providers."""

    @property
    def provider_name(self) -> str:
        """Unique identifier for this search provider."""
        ...

    def availability(self) -> ProviderAvailability:
        """Report current readiness and accounting capabilities."""
        ...

    async def search(self, request: SearchRequest) -> SearchResult:
        """Execute a bounded search returning hits, diagnostics, and errors."""
        ...


@runtime_checkable
class WebRetriever(Protocol):
    """Protocol for bounded public webpage retrieval."""

    async def fetch(self, url: str) -> WebPageDocument:
        """Fetch a public webpage enforcing SSRF, size, and budget controls."""
        ...


@runtime_checkable
class ContentExtractor(Protocol):
    """Protocol for separating retrieval from structured content extraction."""

    def extract(self, document: WebPageDocument) -> ExtractedContent:
        """Extract normalized text and timestamps from a fetched webpage."""
        ...
