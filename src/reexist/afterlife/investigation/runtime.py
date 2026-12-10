"""Resource composition for a single AFTERLIFE investigation."""

from collections.abc import AsyncIterator, Callable
from contextlib import AsyncExitStack, asynccontextmanager

import httpx

from reexist.afterlife.demand import WebResearchDemandProvider
from reexist.afterlife.investigation.workflow import AfterlifePipeline
from reexist.intelligence.depsdev import DepsDevClient, DepsDevConfig
from reexist.intelligence.github import GitHubClient, GitHubConfig
from reexist.intelligence.osv import OSVClient, OSVConfig
from reexist.intelligence.pypi import PyPIClient, PyPIConfig
from reexist.models import InvestigationRequest


@asynccontextmanager
async def open_investigation_pipeline(
    request: InvestigationRequest,
    *,
    github: GitHubConfig | None = None,
    pypi: PyPIConfig | None = None,
    osv: OSVConfig | None = None,
    depsdev: DepsDevConfig | None = None,
    web_provider: WebResearchDemandProvider | None = None,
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

    def transport(provider: str) -> httpx.AsyncBaseTransport | None:
        return transport_factory(provider) if transport_factory is not None else None

    async with AsyncExitStack() as stack:
        github_client = GitHubClient(github_config, http_transport=transport("github"))
        stack.push_async_callback(github_client.aclose)
        await github_client.__aenter__()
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
            osv_client = OSVClient(osv, http_transport=transport("osv"))
            stack.push_async_callback(osv_client.aclose)
            await osv_client.__aenter__()
        depsdev_client = None
        if depsdev is not None:
            depsdev_client = DepsDevClient(depsdev, http_transport=transport("depsdev"))
            stack.push_async_callback(depsdev_client.aclose)
            await depsdev_client.__aenter__()

        yield AfterlifePipeline(
            github_client,
            pypi_client=pypi_client,
            osv_client=osv_client,
            depsdev_client=depsdev_client,
            web_provider=web_provider,
        )
