"""Thin BEFORELIFE adapter consuming shared GitHub, PyPI, and deps.dev intelligence."""

from __future__ import annotations

from reexist.intelligence.depsdev import (
    DepsDevClient,
    DepsDevClientError,
    DepsDevDependencyGraph,
)
from reexist.intelligence.github import (
    GitHubClient,
    GitHubClientError,
    GitHubDiscussion,
    GitHubDiscussionPage,
    GitHubDiscussionsClient,
    GitHubIssueComment,
    GitHubIssueSearchOptions,
    GitHubIssueSearchResult,
    GitHubPaginationInfo,
    GitHubRepositorySearchResult,
)
from reexist.intelligence.pypi import PyPIClient, PyPIClientError, PyPIPackageMetadata
from reexist.models import ErrorSeverity, InvestigationError


class BeforelifeIntelligenceGateway:
    """Consumes Developer A's read-only repository and package intelligence clients."""

    def __init__(
        self,
        *,
        github_client: GitHubClient | None = None,
        discussions_client: GitHubDiscussionsClient | None = None,
        pypi_client: PyPIClient | None = None,
        depsdev_client: DepsDevClient | None = None,
    ) -> None:
        self.github = github_client
        self.discussions = discussions_client
        self.pypi = pypi_client
        self.depsdev = depsdev_client

    async def search_repositories(
        self,
        query: str,
        *,
        language: str | None = None,
        max_results: int = 10,
    ) -> tuple[GitHubRepositorySearchResult | None, list[InvestigationError]]:
        """Search repositories via shared GitHubClient without duplicating clients."""
        if self.github is None:
            return None, []
        effective_query = f"{query} language:{language}" if language else query
        try:
            res = await self.github.search_repositories(
                effective_query,
                sort="stars",
                max_results=max_results,
            )
            return res, []
        except GitHubClientError as exc:
            return None, [
                InvestigationError(
                    code=exc.code,
                    message=str(exc),
                    component="beforelife.intelligence.github",
                    severity=ErrorSeverity.RECOVERABLE,
                    retryable=exc.retryable,
                )
            ]

    async def search_issues(
        self,
        query: str,
        *,
        repository: str | None = None,
        language: str | None = None,
        labels: list[str] | None = None,
        max_results: int = 20,
    ) -> GitHubIssueSearchResult:
        """Search global or repo-scoped GitHub issues via shared GitHubClient."""
        if self.github is None:
            return GitHubIssueSearchResult(
                items=[],
                pagination=GitHubPaginationInfo(page=1, per_page=1, has_next=False),
            )
        options = GitHubIssueSearchOptions(
            repository=repository,
            language=language,
            labels=labels or [],
            sort="reactions",
            max_results=max_results,
        )
        try:
            return await self.github.search_issues(query, options=options)
        except GitHubClientError as exc:
            return GitHubIssueSearchResult(
                items=[],
                pagination=GitHubPaginationInfo(page=1, per_page=1, has_next=False),
                errors=[
                    InvestigationError(
                        code=exc.code,
                        message=str(exc),
                        component="beforelife.intelligence.github_issues",
                        severity=ErrorSeverity.RECOVERABLE,
                        retryable=exc.retryable,
                    )
                ],
            )

    async def list_issue_comments(
        self,
        full_name: str,
        issue_number: int,
        *,
        max_results: int = 10,
    ) -> tuple[list[GitHubIssueComment], list[InvestigationError]]:
        """Fetch bounded issue comments via shared GitHubClient."""
        if self.github is None:
            return [], []
        try:
            comments = await self.github.list_issue_comments(
                full_name, issue_number, max_results=max_results
            )
            return comments, []
        except GitHubClientError as exc:
            return [], [
                InvestigationError(
                    code=exc.code,
                    message=str(exc),
                    component="beforelife.intelligence.github_comments",
                    severity=ErrorSeverity.RECOVERABLE,
                    retryable=exc.retryable,
                )
            ]

    async def list_discussions(
        self,
        full_name: str,
        *,
        page_size: int = 10,
    ) -> GitHubDiscussionPage[GitHubDiscussion]:
        """Fetch bounded GitHub Discussions when token/client is available."""
        if self.discussions is None:
            return GitHubDiscussionPage[GitHubDiscussion](
                repository=full_name,
                availability="unavailable",
                errors=["GitHub Discussions client not configured."],
            )
        return await self.discussions.list_discussions(full_name, page_size=page_size)

    async def get_pypi_package(
        self,
        name: str,
    ) -> tuple[PyPIPackageMetadata | None, list[InvestigationError]]:
        """Fetch PyPI metadata via shared PyPIClient."""
        if self.pypi is None:
            return None, []
        try:
            return await self.pypi.get_package(name), []
        except PyPIClientError as exc:
            return None, [
                InvestigationError(
                    code="PYPI_CLIENT_ERROR",
                    message=str(exc),
                    component="beforelife.intelligence.pypi",
                    severity=ErrorSeverity.RECOVERABLE,
                    retryable=False,
                )
            ]

    async def get_dependency_graph(
        self,
        system: str,
        name: str,
        version: str,
    ) -> tuple[DepsDevDependencyGraph | None, list[InvestigationError]]:
        """Fetch dependency graph via shared DepsDevClient."""
        if self.depsdev is None:
            return None, []
        try:
            return await self.depsdev.get_dependency_graph(system, name, version), []
        except DepsDevClientError as exc:
            return None, [
                InvestigationError(
                    code="DEPSDEV_CLIENT_ERROR",
                    message=str(exc),
                    component="beforelife.intelligence.depsdev",
                    severity=ErrorSeverity.RECOVERABLE,
                    retryable=False,
                )
            ]
