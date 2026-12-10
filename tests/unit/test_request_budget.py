"""Unit tests for investigation-wide RequestBudgetTracker and transport integration."""

from __future__ import annotations

import asyncio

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


@pytest.mark.unit
async def test_tracker_initial_state_consumption_and_exhaustion() -> None:
    """RequestBudgetTracker tracks used, remaining, exhausted, and component counts."""
    budget = InvestigationBudget(max_requests=3)
    tracker = RequestBudgetTracker.from_investigation_budget(budget)

    assert tracker.max_requests == 3
    assert tracker.requests_used == 0
    assert tracker.remaining_requests == 3
    assert tracker.is_exhausted is False

    assert await tracker.consume(component="hn") == 1
    assert await tracker.consume(component="stackexchange") == 2
    assert await tracker.consume(component="hn") == 3

    assert tracker.requests_used == 3
    assert tracker.remaining_requests == 0
    assert tracker.is_exhausted is True
    assert tracker.usage_by_component == {"hn": 2, "stackexchange": 1}

    with pytest.raises(RequestBudgetExhaustedError) as exc_info:
        await tracker.consume(component="discourse")
    assert exc_info.value.max_requests == 3
    assert exc_info.value.requests_used == 3
    assert tracker.requests_used == 3


@pytest.mark.unit
async def test_zero_request_budget_blocks_immediately() -> None:
    """A zero-request budget is immediately exhausted and blocks all outbound calls."""
    tracker = RequestBudgetTracker(max_requests=0)
    assert tracker.is_exhausted is True
    assert tracker.remaining_requests == 0

    called = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal called
        called += 1
        return httpx.Response(200)

    async with SharedHttpTransport(
        http_transport=httpx.MockTransport(handler),
        budget_tracker=tracker,
    ) as transport:
        with pytest.raises(RequestBudgetExhaustedError):
            await transport.get("https://api.example.com/never")

    assert called == 0


@pytest.mark.unit
async def test_concurrent_consumption_never_exceeds_budget() -> None:
    """Concurrent tasks cannot over-consume beyond max_requests."""
    tracker = RequestBudgetTracker(max_requests=5)

    async def try_consume(idx: int) -> bool:
        try:
            await tracker.consume(component=f"worker-{idx}")
            return True
        except RequestBudgetExhaustedError:
            return False

    results = await asyncio.gather(*(try_consume(i) for i in range(20)))
    assert sum(results) == 5
    assert tracker.requests_used == 5
    assert tracker.remaining_requests == 0


@pytest.mark.unit
async def test_retries_consume_budget_and_halt_network_calls_on_exhaustion() -> None:
    """Each retry consumes 1 unit; exhaustion halts further outbound network attempts."""
    network_calls = 0

    async def fake_sleep(_: float) -> None:
        return None

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal network_calls
        network_calls += 1
        return httpx.Response(503)

    tracker = RequestBudgetTracker(max_requests=2)
    cfg = HttpTransportConfig(retry_policy=RetryPolicy(max_retries=5))
    async with SharedHttpTransport(
        cfg,
        http_transport=httpx.MockTransport(handler),
        budget_tracker=tracker,
        sleep_fn=fake_sleep,
    ) as transport:
        # 1 initial attempt + 1 retry = 2 units; 2nd retry hits RequestBudgetExhaustedError
        with pytest.raises(RequestBudgetExhaustedError):
            await transport.get("https://api.example.com/flaky")

        # Subsequent call makes zero network attempts
        with pytest.raises(RequestBudgetExhaustedError):
            await transport.get("https://api.example.com/after")

    assert network_calls == 2
    assert tracker.requests_used == 2
    assert tracker.is_exhausted is True


@pytest.mark.unit
async def test_multiple_transports_share_one_tracker() -> None:
    """Multiple SharedHttpTransport instances share one RequestBudgetTracker."""
    tracker = RequestBudgetTracker(max_requests=3)
    transport_a = SharedHttpTransport(
        http_transport=httpx.MockTransport(lambda _: httpx.Response(200, json={"src": "a"})),
        budget_tracker=tracker,
        component="provider_a",
    )
    transport_b = SharedHttpTransport(
        http_transport=httpx.MockTransport(lambda _: httpx.Response(200, json={"src": "b"})),
        budget_tracker=tracker,
        component="provider_b",
    )

    async with transport_a, transport_b:
        await transport_a.get_json("https://a.example.com/1")
        await transport_b.get_json("https://b.example.com/1")
        await transport_a.get_json("https://a.example.com/2")
        with pytest.raises(RequestBudgetExhaustedError):
            await transport_b.get_json("https://b.example.com/2")

    assert tracker.requests_used == 3
    assert tracker.usage_by_component == {"provider_a": 2, "provider_b": 1}
