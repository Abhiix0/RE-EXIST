"""Provider-independent, typed agent-facing tools for AFTERLIFE."""

from __future__ import annotations

from reexist.afterlife.archaeology import (
    StaticInspectionBudget,
    TechnicalArchaeologyAssessment,
    TechnicalArchaeologyService,
)
from reexist.afterlife.demand import (
    DemandAssessment,
    SurvivingDemandService,
    WebResearchDemandProvider,
)
from reexist.afterlife.discovery import (
    DiscoveryRequest,
    DiscoveryResult,
    RepositoryDiscoveryService,
)
from reexist.afterlife.dormancy import (
    DormancyAssessment,
    classify_dormancy,
    extract_maintenance_signals,
)
from reexist.afterlife.history import HistoricalArchaeologyService, HistoricalAssessment
from reexist.afterlife.investigation import AfterlifePipeline
from reexist.afterlife.licensing import assess_repository_license
from reexist.afterlife.recovery import RecoveryAssessment, assess_recovery
from reexist.intelligence.depsdev import DepsDevClient
from reexist.intelligence.github import GitHubClient
from reexist.intelligence.osv import OSVClient
from reexist.intelligence.pypi import PyPIClient
from reexist.models import InvestigationRequest, InvestigationResult


class AfterlifeToolset:
    """Typed, deterministic tool surface for the shared RE:EXIST reasoning agent."""

    def __init__(
        self,
        github_client: GitHubClient,
        *,
        pypi_client: PyPIClient | None = None,
        osv_client: OSVClient | None = None,
        depsdev_client: DepsDevClient | None = None,
        web_provider: WebResearchDemandProvider | None = None,
    ) -> None:
        self._github = github_client
        self._discovery = RepositoryDiscoveryService(github_client)
        self._history = HistoricalArchaeologyService(github_client)
        self._demand = SurvivingDemandService(
            github_client,
            pypi_client=pypi_client,
            web_provider=web_provider,
        )
        self._archaeology = TechnicalArchaeologyService(github_client)
        self._pipeline = AfterlifePipeline(
            github_client,
            pypi_client=pypi_client,
            osv_client=osv_client,
            depsdev_client=depsdev_client,
            web_provider=web_provider,
        )

    async def discover_repositories(self, request: DiscoveryRequest) -> DiscoveryResult:
        """Discover and prioritize candidate repositories."""
        return await self._discovery.discover(request)

    async def assess_maintenance(self, full_name: str) -> DormancyAssessment:
        """Classify repository maintenance/dormancy status with evidence."""
        repo = await self._github.get_repository(full_name)
        commits = await self._github.list_commits(full_name, max_pages=1, max_items=15)
        releases = await self._github.list_releases(full_name, max_pages=1, max_items=10)
        issues = await self._github.list_issues(full_name, max_pages=1, max_items=20)
        prs = await self._github.list_pull_requests(full_name, max_pages=1, max_items=15)
        signals = extract_maintenance_signals(
            repo,
            repository_name=full_name,
            commits=commits,
            releases=releases,
            issues=issues,
            pull_requests=prs,
        )
        return classify_dormancy(signals)

    async def investigate_history(
        self,
        full_name: str,
        *,
        investigation_id: str,
    ) -> HistoricalAssessment:
        """Construct timeline, lifecycle statements, and fork/successor analysis."""
        return await self._history.assess(full_name, investigation_id=investigation_id)

    async def assess_surviving_demand(
        self,
        full_name: str,
        *,
        investigation_id: str,
        pypi_package: str | None = None,
    ) -> DemandAssessment:
        """Evaluate surviving demand from community signals and verified PyPI metadata."""
        return await self._demand.assess(
            full_name,
            investigation_id=investigation_id,
            pypi_package=pypi_package,
        )

    async def inspect_technical_archaeology(
        self,
        full_name: str,
        *,
        investigation_id: str,
        ref: str = "HEAD",
        budget: StaticInspectionBudget | None = None,
    ) -> TechnicalArchaeologyAssessment:
        """Perform bounded read-only static archaeology on a repository."""
        return await self._archaeology.inspect(
            full_name,
            investigation_id=investigation_id,
            ref=ref,
            budget=budget,
        )

    async def assess_recovery_feasibility(
        self,
        full_name: str,
        *,
        investigation_id: str,
    ) -> RecoveryAssessment:
        """Run licensing, archaeology, and recovery assessment for a repository."""
        repo = await self._github.get_repository(full_name)
        arch = await self._archaeology.inspect(
            full_name,
            investigation_id=investigation_id,
            ref=repo.default_branch,
        )
        lic = assess_repository_license(repo, repository_name=full_name)
        return assess_recovery(full_name, archaeology=arch, license_assessment=lic)

    async def run_afterlife_investigation(
        self,
        request: InvestigationRequest,
    ) -> InvestigationResult:
        """Execute a complete AFTERLIFE investigation returning a shared InvestigationResult."""
        return await self._pipeline.investigate(request)

