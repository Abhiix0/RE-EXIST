"""Production composition for one investigation and its local record."""

from __future__ import annotations

from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager

import httpx

from reexist.afterlife.investigation.models import AfterlifeInvestigationOutput
from reexist.afterlife.investigation.runtime import open_investigation_pipeline
from reexist.afterlife.investigation.workflow import AfterlifePipeline
from reexist.agent.config import ModelProviderConfig
from reexist.agent.cross_lifecycle_research import CrossLifecycleRepositoryResearch
from reexist.agent.orchestrator import AgentOrchestrator
from reexist.beforelife.pipeline import BeforelifePipeline, open_beforelife_pipeline
from reexist.intelligence.depsdev import DepsDevConfig
from reexist.intelligence.github import GitHubClient, GitHubConfig
from reexist.intelligence.osv import OSVConfig
from reexist.intelligence.pypi import PyPIConfig
from reexist.memory import InvestigationRepository, ProviderCache, SQLiteDatabase
from reexist.models import InvestigationRequest, InvestigationResult

TransportFactory = Callable[[str], httpx.AsyncBaseTransport | None]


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

    async def investigate(
        self,
        request: InvestigationRequest,
        *,
        persist: bool = True,
        on_afterlife_details: Callable[[AfterlifeInvestigationOutput], None] | None = None,
    ) -> InvestigationResult:
        @asynccontextmanager
        async def beforelife(child: InvestigationRequest) -> AsyncIterator[BeforelifePipeline]:
            async with open_beforelife_pipeline(
                child,
                github_config=self._github_for(child),
                enable_web_search=self.web_search,
                model_provider=self.model,
                http_transport=self.transport_factory("beforelife")
                if self.transport_factory
                else None,
            ) as pipeline:
                yield pipeline

        @asynccontextmanager
        async def afterlife(child: InvestigationRequest) -> AsyncIterator[AfterlifePipeline]:
            async with open_investigation_pipeline(
                child,
                github=self._github_for(child),
                pypi=None if "pypi" in self.disabled_providers else PyPIConfig(),
                osv=None if "osv" in self.disabled_providers else OSVConfig(),
                depsdev=None if "depsdev" in self.disabled_providers else DepsDevConfig(),
                cache=self.cache,
                transport_factory=self.transport_factory,
            ) as pipeline:
                yield pipeline

        @asynccontextmanager
        async def linked(
            child: InvestigationRequest,
        ) -> AsyncIterator[CrossLifecycleRepositoryResearch]:
            transport = (
                self.transport_factory("relationship_github") if self.transport_factory else None
            )
            async with GitHubClient(self._github_for(child), http_transport=transport) as github:
                yield CrossLifecycleRepositoryResearch(github)

        result = await self.orchestrator.investigate(
            request,
            beforelife_factory=beforelife,
            afterlife_factory=afterlife,
            linked_factory=linked,
            on_afterlife_details=on_afterlife_details,
        )
        if self.repository is not None and persist:
            self.repository.save_result(request, result)
        return result
