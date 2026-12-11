"""Unit tests for typed web research provider contracts."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from pydantic import AnyHttpUrl, ValidationError

from reexist.tools.research import (
    ExtractedContent,
    ProviderAvailability,
    ProviderAvailabilityStatus,
    ResearchDiagnostic,
    SearchHit,
    SearchRequest,
    SearchResult,
    WebPageDocument,
)


@pytest.mark.unit
def test_research_contracts_construct_and_round_trip() -> None:
    """Search, retrieval, and extraction contracts serialize cleanly."""
    req = SearchRequest(query="python async lockfile drift", max_results=5)
    avail = ProviderAvailability(
        provider_name="ddgs",
        status=ProviderAvailabilityStatus.AVAILABLE,
        supports_exact_http_accounting=False,
    )
    hit = SearchHit(
        title="Packaging Pain Points",
        url=AnyHttpUrl("https://example.com/post"),
        snippet="Developers struggle with environment parity.",
        rank=1,
        source_provider="ddgs",
    )
    res = SearchResult(
        query=req.query,
        provider_name="ddgs",
        hits=[hit],
        availability=avail,
        exact_http_accounting=False,
        diagnostics=[
            ResearchDiagnostic(
                provider_name="ddgs",
                stage="search",
                message="Opaque internal HTTP calls; 1 logical query unit consumed.",
            )
        ],
    )
    restored = SearchResult.model_validate_json(res.model_dump_json())
    assert restored == res
    assert restored.hits[0].rank == 1

    doc = WebPageDocument(
        requested_url=AnyHttpUrl("https://example.com/post"),
        final_url=AnyHttpUrl("https://example.com/post"),
        status_code=200,
        content_type="text/html",
        body_text="<html><body><p>Hello</p></body></html>",
        byte_length=38,
    )
    extracted = ExtractedContent(
        source_url=doc.final_url,
        title="Packaging Pain Points",
        published_at=datetime(2026, 12, 1, 10, 0, tzinfo=UTC),
        text="Hello",
        extractor="trafilatura",
    )
    assert ExtractedContent.model_validate_json(extracted.model_dump_json()) == extracted


@pytest.mark.unit
def test_research_contracts_reject_invalid_bounds_and_extra_fields() -> None:
    """Contracts enforce bounds, URLs, and extra='forbid'."""
    with pytest.raises(ValidationError):
        SearchRequest(query="", max_results=5)

    with pytest.raises(ValidationError):
        SearchRequest(query="valid", max_results=100)

    with pytest.raises(ValidationError):
        SearchHit.model_validate(
            {
                "title": "Bad URL",
                "url": "ftp://example.com/file",
                "rank": 1,
                "source_provider": "ddgs",
            }
        )

    with pytest.raises(ValidationError):
        ProviderAvailability.model_validate(
            {
                "provider_name": "ddgs",
                "status": "available",
                "extra_field": True,
            }
        )
