"""Lifecycle regressions for investigation resource composition."""

import asyncio

import httpx
import pytest

from reexist.afterlife.investigation import open_investigation_pipeline
from reexist.afterlife.investigation.budget import ResponseByteBudget
from reexist.afterlife.investigation.runtime import _InvestigationTransport
from reexist.intelligence.depsdev import DepsDevConfig
from reexist.intelligence.github import (
    GitHubBudgetExhaustedError,
    GitHubConfig,
    GitHubResponseError,
)
from reexist.intelligence.osv import OSVBudgetExhaustedError, OSVConfig
from reexist.intelligence.pypi import PyPIConfig
from reexist.models import InvestigationBudget, InvestigationMode, InvestigationRequest
from reexist.tools.budget import RequestBudgetTracker


@pytest.mark.parametrize("exit_mode", ["success", "exception", "cancel", "initialization"])
async def test_runtime_closes_opened_transports(exit_mode: str) -> None:
    opened: list[str] = []
    closed: list[str] = []

    class Transport(httpx.MockTransport):
        def __init__(self, provider: str) -> None:
            super().__init__(lambda request: httpx.Response(200))
            self.provider = provider

        async def aclose(self) -> None:
            closed.append(self.provider)

    def transport_factory(provider: str) -> Transport:
        if exit_mode == "initialization" and provider == "osv":
            raise RuntimeError("transport unavailable")
        opened.append(provider)
        return Transport(provider)

    async def run() -> None:
        request = InvestigationRequest(mode=InvestigationMode.AFTERLIFE, objective="Assess example")
        async with open_investigation_pipeline(
            request,
            pypi=PyPIConfig(),
            osv=OSVConfig(),
            depsdev=DepsDevConfig(),
            transport_factory=transport_factory,
        ):
            if exit_mode == "cancel":
                task = asyncio.current_task()
                assert task is not None
                task.cancel()
                await asyncio.sleep(0)
            if exit_mode == "exception":
                raise RuntimeError("investigation failed")

    if exit_mode == "success":
        await run()
    else:
        expected = asyncio.CancelledError if exit_mode == "cancel" else RuntimeError
        with pytest.raises(expected):
            await asyncio.create_task(run())

    assert opened == (
        ["github", "pypi"]
        if exit_mode == "initialization"
        else ["github", "pypi", "osv", "depsdev"]
    )
    assert closed == list(reversed(opened))


async def test_concurrent_providers_share_the_last_network_attempt() -> None:
    tracker = RequestBudgetTracker(max_requests=1)
    deadline = asyncio.get_running_loop().time() + 10
    requests: list[httpx.Request] = []

    async def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        await asyncio.sleep(0)
        return httpx.Response(200, json={})

    async with (
        httpx.AsyncClient(
            transport=_InvestigationTransport(
                httpx.MockTransport(handler), tracker, "github", deadline
            ),
        ) as github,
        httpx.AsyncClient(
            transport=_InvestigationTransport(
                httpx.MockTransport(handler), tracker, "osv", deadline
            ),
        ) as osv,
    ):
        outcomes = await asyncio.gather(
            github.get("https://api.github.com"),
            osv.post("https://api.osv.dev/v1/query", json={}),
            return_exceptions=True,
        )

    assert sum(isinstance(result, httpx.Response) for result in outcomes) == 1
    assert (
        sum(
            isinstance(result, (GitHubBudgetExhaustedError, OSVBudgetExhaustedError))
            for result in outcomes
        )
        == 1
    )
    assert len(requests) == tracker.requests_used == sum(tracker.usage_by_component.values()) == 1


async def test_runtime_deadline_interrupts_github_backoff() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(429, headers={"Retry-After": "10"})

    request = InvestigationRequest(
        mode=InvestigationMode.AFTERLIFE,
        objective="Assess example",
        target_repository="owner/project",
        budget=InvestigationBudget(max_duration_seconds=1),
    )
    async with (
        asyncio.timeout(4),
        open_investigation_pipeline(
            request,
            github=GitHubConfig(max_retries=2),
            transport_factory=lambda provider: httpx.MockTransport(handler),
        ) as pipeline,
    ):
        output = await pipeline.run_detailed(request)

    assert calls == 1
    assert output.partial_info.is_partial
    assert any(error.code == "GITHUB_TIMEOUT" for error in output.errors)


async def test_runtime_bounds_streaming_responses_before_buffering() -> None:
    tracker = RequestBudgetTracker(max_requests=3)
    received: list[int] = []
    closed: list[bool] = []

    class StreamingResponse(httpx.AsyncByteStream):
        async def __aiter__(self):
            for index in range(3):
                received.append(index)
                yield b"x" * 600

        async def aclose(self) -> None:
            closed.append(True)

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["accept-encoding"] == "identity"
        return httpx.Response(200, stream=StreamingResponse())

    async with httpx.AsyncClient(
        transport=_InvestigationTransport(
            httpx.MockTransport(handler),
            tracker,
            "github",
            asyncio.get_running_loop().time() + 10,
            max_response_bytes=1024,
        )
    ) as client:
        with pytest.raises(GitHubResponseError, match="byte limit"):
            await client.get("https://api.github.com/repos/org/tool")

    assert tracker.requests_used == 1
    assert received == [0, 1]
    assert closed == [True]


async def test_composed_response_byte_budget_reports_the_resource() -> None:
    request = InvestigationRequest(
        mode=InvestigationMode.AFTERLIFE,
        objective="Evaluate response transfer limit",
        target_repository="org/tool",
    )

    def transport(provider: str) -> httpx.MockTransport:
        return httpx.MockTransport(lambda req: httpx.Response(200, content=b"{}" * 300))

    async with open_investigation_pipeline(
        request, transport_factory=transport, max_total_response_bytes=512
    ) as pipeline:
        result = await pipeline.investigate(request)

    assert result.partial_info.budget_exhausted
    assert result.partial_info.reason == "Response byte budget exhausted (512)."


def test_response_budget_rejects_later_provider_bytes() -> None:
    budget = ResponseByteBudget(max_bytes=512)
    assert budget.accept(300)
    assert not budget.accept(300)
    assert budget.exhausted
    assert not budget.accept(1)
    assert budget.used == 300
