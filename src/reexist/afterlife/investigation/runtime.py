"""Resource composition for a single AFTERLIFE investigation."""

import asyncio
from collections.abc import AsyncIterator, Callable
from contextlib import AsyncExitStack, asynccontextmanager

import httpx

from reexist.afterlife.demand import WebResearchDemandProvider
from reexist.afterlife.investigation.workflow import AfterlifePipeline
from reexist.intelligence.depsdev import DepsDevBudgetExhaustedError, DepsDevClient, DepsDevConfig
from reexist.intelligence.github import (
    GitHubBudgetExhaustedError,
    GitHubClient,
    GitHubConfig,
    GitHubTimeoutError,
    GitHubTransport,
)
from reexist.intelligence.osv import OSVBudgetExhaustedError, OSVClient, OSVClientError, OSVConfig
from reexist.intelligence.pypi import PyPIBudgetExhaustedError, PyPIClient, PyPIConfig
from reexist.memory import ProviderCache
from reexist.models import InvestigationRequest
from reexist.tools.budget import RequestBudgetExhaustedError, RequestBudgetTracker


class _DeadlineStream(httpx.AsyncByteStream):
    def __init__(self, stream: httpx.AsyncByteStream, deadline: float, request: httpx.Request):
        self._stream = stream
        self._deadline = deadline
        self._request = request

    async def __aiter__(self) -> AsyncIterator[bytes]:
        iterator = aiter(self._stream)
        while True:
            try:
                async with asyncio.timeout_at(self._deadline):
                    chunk = await anext(iterator)
            except StopAsyncIteration:
                return
            except TimeoutError as exc:
                raise httpx.ReadTimeout(
                    "Investigation deadline exceeded.", request=self._request
                ) from exc
            yield chunk

    async def aclose(self) -> None:
        await self._stream.aclose()


class _InvestigationTransport(httpx.AsyncBaseTransport):
    """Count only requests passed to the underlying HTTP transport."""

    def __init__(
        self,
        delegate: httpx.AsyncBaseTransport,
        tracker: RequestBudgetTracker,
        provider: str,
        deadline: float,
    ) -> None:
        self._delegate = delegate
        self._tracker = tracker
        self._provider = provider
        self._deadline = deadline

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        if asyncio.get_running_loop().time() >= self._deadline:
            raise httpx.ReadTimeout("Investigation deadline exceeded.", request=request)
        try:
            await self._tracker.consume(component=self._provider)
        except RequestBudgetExhaustedError as exc:
            # Keep budget exhaustion outside the provider's retryable HTTP errors.
            if self._provider == "github":
                raise GitHubBudgetExhaustedError(exc.max_requests) from exc
            if self._provider == "pypi":
                raise PyPIBudgetExhaustedError(str(exc)) from exc
            if self._provider == "osv":
                raise OSVBudgetExhaustedError(str(exc)) from exc
            raise DepsDevBudgetExhaustedError(str(exc)) from exc
        try:
            async with asyncio.timeout_at(self._deadline):
                response = await self._delegate.handle_async_request(request)
        except TimeoutError as exc:
            raise httpx.ReadTimeout("Investigation deadline exceeded.", request=request) from exc
        assert isinstance(response.stream, httpx.AsyncByteStream)
        response.stream = _DeadlineStream(response.stream, self._deadline, request)
        return response

    async def aclose(self) -> None:
        await self._delegate.aclose()


@asynccontextmanager
async def open_investigation_pipeline(
    request: InvestigationRequest,
    *,
    github: GitHubConfig | None = None,
    pypi: PyPIConfig | None = None,
    osv: OSVConfig | None = None,
    depsdev: DepsDevConfig | None = None,
    web_provider: WebResearchDemandProvider | None = None,
    cache: ProviderCache | None = None,
    cache_ttl_seconds: int = 3600,
    transport_factory: Callable[[str], httpx.AsyncBaseTransport | None] | None = None,
    pipeline_factory: Callable[[GitHubClient], AfterlifePipeline] | None = None,
) -> AsyncIterator[AfterlifePipeline]:
    """Open the configured clients and close them in reverse order on exit.

    Optional clients are disabled when their configuration is omitted. The
    caller owns any injected web provider.
    """
    github_config = github or GitHubConfig()
    github_config = github_config.model_copy(
        update={"request_budget": min(github_config.request_budget, request.budget.max_requests)}
    )

    tracker = RequestBudgetTracker.from_investigation_budget(request.budget)
    deadline = asyncio.get_running_loop().time() + request.budget.max_duration_seconds

    def transport(provider: str) -> httpx.AsyncBaseTransport:
        delegate = transport_factory(provider) if transport_factory is not None else None
        return _InvestigationTransport(
            delegate if delegate is not None else httpx.AsyncHTTPTransport(),
            tracker,
            provider,
            deadline,
        )

    async def sleep(delay: float) -> None:
        async with asyncio.timeout_at(deadline):
            await asyncio.sleep(delay)

    async def github_sleep(delay: float) -> None:
        try:
            await sleep(delay)
        except TimeoutError as exc:
            raise GitHubTimeoutError("Investigation deadline exceeded during backoff.") from exc

    async def osv_sleep(delay: float) -> None:
        try:
            await sleep(delay)
        except TimeoutError as exc:
            raise OSVClientError("Investigation deadline exceeded during backoff.") from exc

    async with AsyncExitStack() as stack:
        github_transport = GitHubTransport(
            github_config, http_transport=transport("github"), sleep_fn=github_sleep
        )
        stack.push_async_callback(github_transport.aclose)
        await github_transport.__aenter__()
        github_client = GitHubClient(github_config, transport=github_transport)
        if pipeline_factory is not None:
            yield pipeline_factory(github_client)
            return

        pypi_client = None
        if pypi is not None:
            pypi_client = PyPIClient(pypi, http_transport=transport("pypi"))
            stack.push_async_callback(pypi_client.aclose)
            await pypi_client.__aenter__()
        osv_client = None
        if osv is not None:
            osv_client = OSVClient(osv, http_transport=transport("osv"), sleep_fn=osv_sleep)
            stack.push_async_callback(osv_client.aclose)
            await osv_client.__aenter__()
        depsdev_client = None
        if depsdev is not None:
            depsdev_client = DepsDevClient(
                depsdev,
                http_transport=transport("depsdev"),
                cache=cache,
                cache_ttl_seconds=cache_ttl_seconds,
            )
            stack.push_async_callback(depsdev_client.aclose)
            await depsdev_client.__aenter__()

        yield AfterlifePipeline(
            github_client,
            pypi_client=pypi_client,
            osv_client=osv_client,
            depsdev_client=depsdev_client,
            web_provider=web_provider,
            request_tracker=tracker,
        )
