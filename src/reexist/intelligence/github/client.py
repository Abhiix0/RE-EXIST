"""High-level asynchronous, read-only GitHub intelligence client."""

from __future__ import annotations

from types import TracebackType
from typing import Any, Literal

import httpx

from reexist.intelligence.github.config import GitHubConfig
from reexist.intelligence.github.errors import GitHubQueryError, GitHubResponseError
from reexist.intelligence.github.models import (
    GitHubPaginationInfo,
    GitHubRepository,
    GitHubRepositorySearchResult,
    parse_repo_slug,
)
from reexist.intelligence.github.transport import GitHubRateLimitState, GitHubTransport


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
