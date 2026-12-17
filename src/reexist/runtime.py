"""Production composition for one investigation and its local record."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator, Callable
from contextlib import AbstractAsyncContextManager, asynccontextmanager

import httpx

from reexist.afterlife.investigation.budget import ResponseByteBudget
from reexist.afterlife.investigation.models import AfterlifeInvestigationOutput
from reexist.afterlife.investigation.runtime import (
    InvestigationTransport,
    open_investigation_pipeline,
)
from reexist.afterlife.investigation.workflow import AfterlifePipeline
from reexist.agent.config import ModelProviderConfig
from reexist.agent.cross_lifecycle_research import CrossLifecycleRepositoryResearch
from reexist.agent.orchestrator import AgentOrchestrator
from reexist.beforelife.pipeline import (
    BeforelifeInvestigationOutput,
    BeforelifePipeline,
    open_beforelife_pipeline,
)
from reexist.intelligence.depsdev import DepsDevConfig
from reexist.intelligence.github import GitHubClient, GitHubConfig
from reexist.intelligence.osv import OSVConfig
from reexist.intelligence.pypi import PyPIConfig
from reexist.memory import InvestigationRepository, ProviderCache, SQLiteDatabase
from reexist.models import InvestigationRequest, InvestigationResult, ReexistBaseModel
from reexist.tools.budget import RequestBudgetTracker

TransportFactory = Callable[[str], httpx.AsyncBaseTransport | None]


class FoundationDetails(ReexistBaseModel):
    """Typed foundation snapshots saved with a single top-level investigation."""

    beforelife: BeforelifeInvestigationOutput | None = None
    afterlife: AfterlifeInvestigationOutput | None = None


class InvestigationRuntime:
    """Compose the existing foundations and agent with one local persistence owner."""

    def __init__(
        self,
        *,
        database: SQLiteDatabase | None = None,
        github: GitHubConfig | None = None,
        model: ModelProviderConfig | None = None,
        web_search: bool = True,
        disabled_providers: frozenset[str] = frozenset(),
        use_cache: bool = True,
        transports: TransportFactory | None = None,
    ) -> None:
        self.repository = InvestigationRepository(database) if database else None
        self.cache = ProviderCache(database) if database and use_cache else None
        self.github = github if github is not None else GitHubConfig.from_env()
        self.model = model
        self.web_search = web_search
        self.disabled_providers = disabled_providers
        self.transport_factory = transports
        self.orchestrator = AgentOrchestrator()

    def _github_for(self, request: InvestigationRequest) -> GitHubConfig:
        return self.github.model_copy(
            update={"request_budget": min(request.budget.max_requests, self.github.request_budget)}
        )

    def open_recovery_pipeline(
        self,
        request: InvestigationRequest,
        *,
        pipeline_factory: Callable[[GitHubClient], AfterlifePipeline] | None = None,
        request_tracker: RequestBudgetTracker | None = None,
        shared_response_budget: ResponseByteBudget | None = None,
        investigation_deadline: float | None = None,
    ) -> AbstractAsyncContextManager[AfterlifePipeline]:
        """Open shared AFTERLIFE provider configuration for standalone and agent callers."""
        return open_investigation_pipeline(
            request,
            github=self._github_for(request),
            pypi=None if "pypi" in self.disabled_providers else PyPIConfig(),
            osv=None if "osv" in self.disabled_providers else OSVConfig(),
            depsdev=None if "depsdev" in self.disabled_providers else DepsDevConfig(),
            cache=self.cache,
            transport_factory=self.transport_factory,
            pipeline_factory=pipeline_factory,
            request_tracker=request_tracker,
            shared_response_budget=shared_response_budget,
            investigation_deadline=investigation_deadline,
        )

    async def investigate(
        self,
        request: InvestigationRequest,
        *,
        persist: bool = True,
        on_afterlife_details: Callable[[AfterlifeInvestigationOutput], None] | None = None,
    ) -> InvestigationResult:
        parent = RequestBudgetTracker.from_investigation_budget(request.budget)
        response_budget = ResponseByteBudget(16_000_000)
        deadline = asyncio.get_running_loop().time() + request.budget.max_duration_seconds

        def allocation(child: InvestigationRequest) -> RequestBudgetTracker:
            return RequestBudgetTracker(max_requests=child.budget.max_requests, parent=parent)

        details = FoundationDetails()

        def capture_afterlife(output: AfterlifeInvestigationOutput) -> None:
            details.afterlife = output
            if on_afterlife_details is not None:
                on_afterlife_details(output)

        def capture_beforelife(output: BeforelifeInvestigationOutput) -> None:
            details.beforelife = output

        @asynccontextmanager
        async def beforelife(child: InvestigationRequest) -> AsyncIterator[BeforelifePipeline]:
            async with open_beforelife_pipeline(
                child,
                github_config=self._github_for(child),
                enable_web_search=self.web_search,
                model_provider=self.model,
                request_tracker=allocation(child),
                response_budget=response_budget,
                investigation_deadline=deadline,
                http_transport=self.transport_factory("beforelife")
                if self.transport_factory
                else None,
            ) as pipeline:
                yield pipeline

        @asynccontextmanager
        async def afterlife(child: InvestigationRequest) -> AsyncIterator[AfterlifePipeline]:
            async with self.open_recovery_pipeline(
                child,
                request_tracker=allocation(child),
                shared_response_budget=response_budget,
                investigation_deadline=deadline,
            ) as pipeline:
                yield pipeline

        @asynccontextmanager
        async def linked(
            child: InvestigationRequest,
        ) -> AsyncIterator[CrossLifecycleRepositoryResearch]:
            transport = (
                self.transport_factory("relationship_github") if self.transport_factory else None
            )
            config = self._github_for(child)
            counted = InvestigationTransport(
                transport or httpx.AsyncHTTPTransport(),
                allocation(child),
                "github",
                deadline,
                max_response_bytes=config.max_response_bytes,
                response_budget=response_budget,
            )
            async with GitHubClient(config, http_transport=counted) as github:
                yield CrossLifecycleRepositoryResearch(github)

        result = await self.orchestrator.investigate(
            request,
            beforelife_factory=beforelife,
            afterlife_factory=afterlife,
            linked_factory=linked,
            on_afterlife_details=capture_afterlife,
            on_beforelife_details=capture_beforelife,
        )
        if self.repository is not None and persist:
            self.repository.save_result(request, result, details_json=details.model_dump_json())
        return result
