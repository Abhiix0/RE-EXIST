"""Integration tests for shared HTTP transport and investigation-wide budget tracking."""

from __future__ import annotations

import httpx
import pytest

from reexist.models import InvestigationBudget
from reexist.tools import (
    HttpTransportConfig,
    RequestBudgetExhaustedError,
    RequestBudgetTracker,
    RetryPolicy,
    SharedHttpTransport,
)


class _MockForumProvider:
    """Representative BEFORELIFE-style provider consuming the shared transport & budget."""

    def __init__(self, transport: SharedHttpTransport) -> None:
        self._transport = transport

    async def fetch_topic(self, topic_id: int) -> dict[str, object]:
        payload = await self._transport.get_json(
            f"https://forum.example.com/topics/{topic_id}.json",
            component="forum_provider",
        )
        assert isinstance(payload, dict)
        return payload


class _MockRegistryProvider:
    """Representative second provider sharing the same investigation budget."""

    def __init__(self, transport: SharedHttpTransport) -> None:
        self._transport = transport

    async def fetch_package(self, name: str) -> dict[str, object]:
        payload = await self._transport.get_json(
            f"https://registry.example.com/packages/{name}.json",
            component="registry_provider",
        )
        assert isinstance(payload, dict)
        return payload


@pytest.mark.integration
async def test_two_providers_share_single_investigation_budget_including_retries() -> None:
    """Combined requests + retries across two providers cannot exceed InvestigationBudget."""
    budget = InvestigationBudget(max_requests=4)
    tracker = RequestBudgetTracker.from_investigation_budget(budget)

    forum_calls = 0
    registry_calls = 0

    async def fake_sleep(_: float) -> None:
        return None

    def forum_handler(request: httpx.Request) -> httpx.Response:
        nonlocal forum_calls
        forum_calls += 1
        # First call returns 503 (triggers 1 retry -> 2 units total), second succeeds
        if forum_calls == 1:
            return httpx.Response(503)
        return httpx.Response(200, json={"topic": "async-lock"})

    def registry_handler(request: httpx.Request) -> httpx.Response:
        nonlocal registry_calls
        registry_calls += 1
        return httpx.Response(200, json={"package": "reexist"})

    cfg = HttpTransportConfig(retry_policy=RetryPolicy(max_retries=2))
    forum_transport = SharedHttpTransport(
        cfg,
        http_transport=httpx.MockTransport(forum_handler),
        budget_tracker=tracker,
        sleep_fn=fake_sleep,
    )
    registry_transport = SharedHttpTransport(
        cfg,
        http_transport=httpx.MockTransport(registry_handler),
        budget_tracker=tracker,
        sleep_fn=fake_sleep,
    )

    async with forum_transport, registry_transport:
        forum = _MockForumProvider(forum_transport)
        registry = _MockRegistryProvider(registry_transport)

        # Consumes 2 units (1 failed 503 + 1 retry 200)
        topic = await forum.fetch_topic(42)
        assert topic == {"topic": "async-lock"}
        assert tracker.remaining_requests == 2

        # Consumes 2 units across two registry calls -> reaches max_requests=4
        pkg1 = await registry.fetch_package("httpx")
        pkg2 = await registry.fetch_package("pydantic")
        assert pkg1["package"] == "reexist"
        assert pkg2["package"] == "reexist"
        assert tracker.is_exhausted is True

        # Next call from either provider fails immediately with 0 outbound network calls
        with pytest.raises(RequestBudgetExhaustedError):
            await forum.fetch_topic(99)

    assert forum_calls == 2
    assert registry_calls == 2
    assert tracker.requests_used == 4
    assert tracker.usage_by_component == {
        "forum_provider": 2,
        "registry_provider": 2,
    }
