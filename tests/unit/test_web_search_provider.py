"""Unit tests for the bounded DDGS web search provider."""

from __future__ import annotations

import time

import pytest

from reexist.tools.budget import RequestBudgetTracker
from reexist.tools.research import (
    DDGSWebSearchProvider,
    ProviderAvailabilityStatus,
    SearchRequest,
    WebSearchProvider,
)


@pytest.mark.unit
async def test_ddgs_search_normalizes_hits_and_tracks_logical_budget() -> None:
    """DDGSWebSearchProvider satisfies WebSearchProvider and bounds/normalizes hits."""
    tracker = RequestBudgetTracker(max_requests=2)

    def fake_search(req: SearchRequest) -> list[dict[str, object]]:
        return [
            {
                "title": "Valid Result",
                "href": "https://example.com/1",
                "body": "Helpful snippet",
            },
            {
                "title": "Invalid URL",
                "href": "javascript:alert(1)",
                "body": "Should be skipped",
            },
            {
                "title": "Second Valid",
                "href": "https://example.com/2",
                "body": "Another snippet",
            },
        ]

    provider = DDGSWebSearchProvider(budget_tracker=tracker, search_fn=fake_search)
    assert isinstance(provider, WebSearchProvider)
    assert provider.availability().supports_exact_http_accounting is False

    res = await provider.search(SearchRequest(query="python cli", max_results=2))
    assert res.exact_http_accounting is False
    assert len(res.hits) == 1
    assert res.hits[0].title == "Valid Result"
    assert tracker.requests_used == 1
    assert any("Skipped search item #2" in d.message for d in res.diagnostics)

    # Consume remaining budget and verify exhaustion stops search cleanly
    await tracker.consume(component="other")
    exhausted_res = await provider.search(SearchRequest(query="python cli"))
    assert exhausted_res.hits == []
    assert exhausted_res.partial_info.budget_exhausted is True
    assert exhausted_res.errors[0].code == "REQUEST_BUDGET_EXHAUSTED"


@pytest.mark.unit
async def test_ddgs_search_handles_timeout_and_disabled_state() -> None:
    """Timeouts and disabled state return degraded/disabled SearchResult cleanly."""
    disabled = DDGSWebSearchProvider(enabled=False)
    res_disabled = await disabled.search(SearchRequest(query="test"))
    assert res_disabled.availability.status == ProviderAvailabilityStatus.DISABLED
    assert res_disabled.hits == []

    def slow_search(req: SearchRequest) -> list[dict[str, object]]:
        time.sleep(0.2)
        return []

    provider = DDGSWebSearchProvider(search_fn=slow_search)
    res_timeout = await provider.search(SearchRequest(query="slow", timeout_seconds=0.05))
    assert res_timeout.availability.status == ProviderAvailabilityStatus.DEGRADED
    assert res_timeout.errors[0].code == "WEB_SEARCH_TIMEOUT"
    assert res_timeout.partial_info.is_partial is True
