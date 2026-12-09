"""High-level asynchronous, read-only GitHub intelligence client."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from types import TracebackType
from typing import Any, Literal, TypeVar

import httpx
from pydantic import BaseModel

from reexist.intelligence.github.config import GitHubConfig
from reexist.intelligence.github.errors import GitHubQueryError, GitHubResponseError
from reexist.intelligence.github.models import (
    GitHubCommit,
    GitHubContributor,
    GitHubFork,
    GitHubIssue,
    GitHubIssueComment,
    GitHubPaginationInfo,
    GitHubPullRequest,
    GitHubRelease,
    GitHubRepository,
    GitHubRepositorySearchResult,
    parse_repo_slug,
)
from reexist.intelligence.github.transport import GitHubRateLimitState, GitHubTransport

_ModelT = TypeVar("_ModelT", bound=BaseModel)


class GitHubClient:
    """Typed, read-only asynchronous client for GitHub repository intelligence."""

    def __init__(
        self,
        config: GitHubConfig | None = None,
        *,
        transport: GitHubTransport | None = None,
        http_transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.config = config or GitHubConfig()
        self._transport = transport or GitHubTransport(
            self.config,
            http_transport=http_transport,
        )
        self._owns_transport = transport is None

    @property
    def requests_used(self) -> int:
        """Total outbound HTTP requests consumed."""
        return self._transport.requests_used

    @property
    def remaining_budget(self) -> int:
        """Remaining outbound HTTP requests in the configured budget."""
        return self._transport.remaining_budget

    @property
    def rate_limit_state(self) -> GitHubRateLimitState:
        """Latest observed GitHub rate-limit header state."""
        return self._transport.rate_limit_state

    async def __aenter__(self) -> GitHubClient:
        await self._transport.__aenter__()
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        await self.aclose()

    async def aclose(self) -> None:
        """Close the underlying transport if owned by this client."""
        if self._owns_transport:
            await self._transport.aclose()

    async def search_repositories(
        self,
        query: str,
        *,
        sort: Literal["stars", "forks", "help-wanted-issues", "updated"] | None = None,
        order: Literal["desc", "asc"] = "desc",
        per_page: int | None = None,
        max_pages: int | None = None,
        max_results: int | None = None,
    ) -> GitHubRepositorySearchResult:
        """Search public GitHub repositories with bounded pagination."""
        cleaned_query = query.strip()
        if not cleaned_query:
            raise GitHubQueryError("Search query must not be empty.", status_code=400)

        effective_per_page = min(100, per_page or self.config.per_page)
        params: dict[str, str | int] = {
            "q": cleaned_query,
            "order": order,
            "per_page": effective_per_page,
        }
        if sort is not None:
            params["sort"] = sort

        items: list[GitHubRepository] = []
        total_count = 0
        incomplete_results = False
        pages_fetched = 0
        has_more = False

        async for payload, page_num, page_has_more in self._transport.get_paginated(
            "/search/repositories",
            params=params,
            max_pages=max_pages,
        ):
            if not isinstance(payload, dict):
                raise GitHubResponseError("Expected JSON object from GitHub search API.")
            pages_fetched = page_num
            total_count = int(payload.get("total_count", 0))
            incomplete_results = incomplete_results or bool(
                payload.get("incomplete_results", False)
            )
            raw_items: Any = payload.get("items", [])
            if not isinstance(raw_items, list):
                raise GitHubResponseError("Expected 'items' list in GitHub search response.")

            for raw_item in raw_items:
                items.append(GitHubRepository.model_validate(raw_item))
                if max_results is not None and len(items) >= max_results:
                    has_more = page_has_more or len(items) < total_count
                    return GitHubRepositorySearchResult(
                        total_count=total_count,
                        incomplete_results=incomplete_results,
                        items=items,
                        pagination=GitHubPaginationInfo(
                            page=page_num,
                            per_page=effective_per_page,
                            pages_fetched=pages_fetched,
                            has_more=has_more,
                            total_count=total_count,
                            incomplete_results=incomplete_results,
                        ),
                    )

            has_more = page_has_more
            if not raw_items:
                break

        return GitHubRepositorySearchResult(
            total_count=total_count,
            incomplete_results=incomplete_results,
            items=items,
            pagination=GitHubPaginationInfo(
                page=max(1, pages_fetched),
                per_page=effective_per_page,
                pages_fetched=pages_fetched,
                has_more=has_more,
                total_count=total_count,
                incomplete_results=incomplete_results,
            ),
        )

    async def get_repository(self, full_name: str) -> GitHubRepository:
        """Retrieve typed metadata for a repository (`owner/repo`)."""
        owner, repo = parse_repo_slug(full_name)
        payload = await self._transport.get_json(f"/repos/{owner}/{repo}")
        if not isinstance(payload, dict):
            raise GitHubResponseError("Expected JSON object from GitHub repository endpoint.")
        return GitHubRepository.model_validate(payload)

    async def get_repository_topics(self, full_name: str) -> list[str]:
        """Retrieve topic tags for a repository (`owner/repo`)."""
        owner, repo = parse_repo_slug(full_name)
        payload = await self._transport.get_json(f"/repos/{owner}/{repo}/topics")
        if not isinstance(payload, dict) or not isinstance(payload.get("names", []), list):
            raise GitHubResponseError("Expected 'names' list from GitHub topics endpoint.")
        return [str(topic) for topic in payload.get("names", [])]

    async def _collect_paginated(
        self,
        path: str,
        model_cls: type[_ModelT],
        *,
        params: dict[str, str | int] | None = None,
        per_page: int | None = None,
        max_pages: int | None = None,
        max_items: int | None = None,
        item_filter: Callable[[_ModelT], bool] | None = None,
    ) -> list[_ModelT]:
        query_params: dict[str, str | int] = dict(params or {})
        query_params["per_page"] = min(100, per_page or self.config.per_page)

        collected: list[_ModelT] = []
        async for payload, _page_num, _has_more in self._transport.get_paginated(
            path,
            params=query_params,
            max_pages=max_pages,
        ):
            if not isinstance(payload, list):
                raise GitHubResponseError(f"Expected JSON list from {path}.")
            for raw_item in payload:
                item = model_cls.model_validate(raw_item)
                if item_filter is not None and not item_filter(item):
                    continue
                collected.append(item)
                if max_items is not None and len(collected) >= max_items:
                    return collected
            if not payload:
                break
        return collected

    async def list_commits(
        self,
        full_name: str,
        *,
        sha: str | None = None,
        since: datetime | None = None,
        until: datetime | None = None,
        per_page: int | None = None,
        max_pages: int | None = None,
        max_items: int | None = None,
    ) -> list[GitHubCommit]:
        """Retrieve bounded commit history for a repository."""
        owner, repo = parse_repo_slug(full_name)
        params: dict[str, str | int] = {}
        if sha is not None:
            params["sha"] = sha
        if since is not None:
            if since.tzinfo is None:
                raise ValueError("since timestamp must be timezone-aware.")
            params["since"] = since.isoformat()
        if until is not None:
            if until.tzinfo is None:
                raise ValueError("until timestamp must be timezone-aware.")
            params["until"] = until.isoformat()

        try:
            return await self._collect_paginated(
                f"/repos/{owner}/{repo}/commits",
                GitHubCommit,
                params=params,
                per_page=per_page,
                max_pages=max_pages,
                max_items=max_items,
            )
        except GitHubResponseError as exc:
            if exc.status_code == 409:
                # GitHub returns 409 Conflict for an empty Git repository with no commits.
                return []
            raise

    async def list_releases(
        self,
        full_name: str,
        *,
        per_page: int | None = None,
        max_pages: int | None = None,
        max_items: int | None = None,
    ) -> list[GitHubRelease]:
        """Retrieve bounded release history for a repository."""
        owner, repo = parse_repo_slug(full_name)
        return await self._collect_paginated(
            f"/repos/{owner}/{repo}/releases",
            GitHubRelease,
            per_page=per_page,
            max_pages=max_pages,
            max_items=max_items,
        )

    async def list_contributors(
        self,
        full_name: str,
        *,
        include_anonymous: bool = False,
        per_page: int | None = None,
        max_pages: int | None = None,
        max_items: int | None = None,
    ) -> list[GitHubContributor]:
        """Retrieve bounded contributor summaries for a repository."""
        owner, repo = parse_repo_slug(full_name)
        params: dict[str, str | int] = {}
        if include_anonymous:
            params["anon"] = 1
        return await self._collect_paginated(
            f"/repos/{owner}/{repo}/contributors",
            GitHubContributor,
            params=params,
            per_page=per_page,
            max_pages=max_pages,
            max_items=max_items,
        )

    async def list_forks(
        self,
        full_name: str,
        *,
        sort: Literal["newest", "oldest", "stargazers", "watchers"] = "newest",
        per_page: int | None = None,
        max_pages: int | None = None,
        max_items: int | None = None,
    ) -> list[GitHubFork]:
        """Retrieve bounded repository forks."""
        owner, repo = parse_repo_slug(full_name)
        return await self._collect_paginated(
            f"/repos/{owner}/{repo}/forks",
            GitHubFork,
            params={"sort": sort},
            per_page=per_page,
            max_pages=max_pages,
            max_items=max_items,
        )

    async def list_issues(
        self,
        full_name: str,
        *,
        state: Literal["open", "closed", "all"] = "all",
        sort: Literal["created", "updated", "comments"] = "updated",
        direction: Literal["asc", "desc"] = "desc",
        since: datetime | None = None,
        include_pull_requests: bool = False,
        per_page: int | None = None,
        max_pages: int | None = None,
        max_items: int | None = None,
    ) -> list[GitHubIssue]:
        """Retrieve bounded repository issues, distinguishing PRs from GitHub's issues API."""
        owner, repo = parse_repo_slug(full_name)
        params: dict[str, str | int] = {
            "state": state,
            "sort": sort,
            "direction": direction,
        }
        if since is not None:
            if since.tzinfo is None:
                raise ValueError("since timestamp must be timezone-aware.")
            params["since"] = since.isoformat()

        return await self._collect_paginated(
            f"/repos/{owner}/{repo}/issues",
            GitHubIssue,
            params=params,
            per_page=per_page,
            max_pages=max_pages,
            max_items=max_items,
            item_filter=None if include_pull_requests else (lambda item: not item.is_pull_request),
        )

    async def list_issue_comments(
        self,
        full_name: str,
        issue_number: int,
        *,
        since: datetime | None = None,
        per_page: int | None = None,
        max_pages: int | None = None,
        max_items: int | None = None,
    ) -> list[GitHubIssueComment]:
        """Retrieve bounded comments for a specific repository issue."""
        owner, repo = parse_repo_slug(full_name)
        if issue_number < 1:
            raise ValueError("issue_number must be >= 1.")
        params: dict[str, str | int] = {}
        if since is not None:
            if since.tzinfo is None:
                raise ValueError("since timestamp must be timezone-aware.")
            params["since"] = since.isoformat()

        comments = await self._collect_paginated(
            f"/repos/{owner}/{repo}/issues/{issue_number}/comments",
            GitHubIssueComment,
            params=params,
            per_page=per_page,
            max_pages=max_pages,
            max_items=max_items,
        )
        for comment in comments:
            if comment.issue_number is None:
                comment.issue_number = issue_number
        return comments

    async def list_pull_requests(
        self,
        full_name: str,
        *,
        state: Literal["open", "closed", "all"] = "all",
        sort: Literal["created", "updated", "popularity", "long-running"] = "updated",
        direction: Literal["asc", "desc"] = "desc",
        per_page: int | None = None,
        max_pages: int | None = None,
        max_items: int | None = None,
    ) -> list[GitHubPullRequest]:
        """Retrieve bounded pull requests for a repository."""
        owner, repo = parse_repo_slug(full_name)
        return await self._collect_paginated(
            f"/repos/{owner}/{repo}/pulls",
            GitHubPullRequest,
            params={"state": state, "sort": sort, "direction": direction},
            per_page=per_page,
            max_pages=max_pages,
            max_items=max_items,
        )
