"""Bounded cross-repository issue search using GitHub's REST Search API."""

from datetime import date
from typing import Literal
from urllib.parse import urlsplit

from pydantic import AwareDatetime, Field

from reexist.intelligence.github.errors import (
    GitHubClientError,
    GitHubQueryError,
    GitHubResponseError,
)
from reexist.intelligence.github.models import GitHubIssue, GitHubPaginationInfo, parse_repo_slug
from reexist.intelligence.github.provenance import to_investigation_error
from reexist.intelligence.github.transport import GitHubTransport
from reexist.models import InvestigationError, ReexistBaseModel, utc_now


class GitHubIssueSearchOptions(ReexistBaseModel):
    """Filters and retrieval bounds for a lexical issue search."""

    repository: str | None = None
    language: str | None = None
    state: Literal["open", "closed"] | None = None
    created_from: date | None = None
    created_to: date | None = None
    updated_from: date | None = None
    updated_to: date | None = None
    labels: list[str] = Field(default_factory=list, max_length=5)
    sort: Literal["comments", "reactions", "interactions", "created", "updated"] | None = None
    order: Literal["asc", "desc"] = "desc"
    per_page: int | None = Field(default=None, ge=1, le=100)
    max_pages: int | None = Field(default=None, ge=1, le=100)
    max_results: int = Field(default=50, ge=1, le=1000)


class GitHubIssueSearchHit(GitHubIssue):
    """A search result with repository identity and page retrieval time."""

    repository: str
    retrieved_at: AwareDatetime


class GitHubIssueSearchResult(ReexistBaseModel):
    """Bounded results and provider completeness indicators."""

    items: list[GitHubIssueSearchHit] = Field(default_factory=list)
    pagination: GitHubPaginationInfo
    provider_cap_hit: bool = False
    errors: list[InvestigationError] = Field(default_factory=list)


def _quoted(value: str) -> str:
    if (
        not value.strip()
        or len(value) > 100
        or any(char in value for char in ('"', "\\", "\r", "\n", "\x00"))
    ):
        raise GitHubQueryError("Invalid issue search qualifier.", status_code=400)
    return f'"{value.strip()}"'


def _search_query(query: str, options: GitHubIssueSearchOptions) -> str:
    query = query.strip()
    if not query or len(query) > 256 or any(ord(char) < 32 for char in query):
        raise GitHubQueryError(
            "Issue search query must contain 1 to 256 characters.", status_code=400
        )
    parts = [query, "is:issue"]
    if options.repository is not None:
        try:
            owner, repo = parse_repo_slug(options.repository)
        except ValueError as exc:
            raise GitHubQueryError("Invalid repository search qualifier.", status_code=400) from exc
        parts.append(f"repo:{owner}/{repo}")
    if options.language is not None:
        parts.append(f"language:{_quoted(options.language)}")
    if options.state is not None:
        parts.append(f"state:{options.state}")
    parts.extend(f"label:{_quoted(label)}" for label in options.labels)
    for name, start, end in (
        ("created", options.created_from, options.created_to),
        ("updated", options.updated_from, options.updated_to),
    ):
        if start is not None and end is not None:
            if start > end:
                raise GitHubQueryError(f"Invalid {name} date window.", status_code=400)
            parts.append(f"{name}:{start}..{end}")
        elif start is not None:
            parts.append(f"{name}:>={start}")
        elif end is not None:
            parts.append(f"{name}:<={end}")
    return " ".join(parts)


async def search_issues(
    transport: GitHubTransport, query: str, options: GitHubIssueSearchOptions
) -> GitHubIssueSearchResult:
    """Execute issue search while preserving pages acquired before provider failures."""
    per_page = options.per_page or min(transport.config.per_page, options.max_results)
    params: dict[str, str | int] = {
        "q": _search_query(query, options),
        "order": options.order,
        "per_page": per_page,
    }
    if options.sort:
        params["sort"] = options.sort

    items: dict[int, GitHubIssueSearchHit] = {}
    errors: list[InvestigationError] = []
    pages_fetched = 0
    total_count = 0
    incomplete_results = False
    has_more = False
    raw_seen = 0
    try:
        async for payload, page, page_has_more in transport.get_paginated(
            "/search/issues",
            params=params,
            max_pages=min(
                options.max_pages or transport.config.max_pages, (1000 + per_page - 1) // per_page
            ),
        ):
            if not isinstance(payload, dict) or not isinstance(payload.get("items"), list):
                raise GitHubResponseError("Invalid page from GitHub issue search.")
            count = payload.get("total_count")
            if not isinstance(count, int) or isinstance(count, bool) or count < 0:
                raise GitHubResponseError("Invalid result count from GitHub issue search.")
            pages_fetched = page
            total_count = max(total_count, count)
            incomplete_results |= bool(payload.get("incomplete_results"))
            has_more = page_has_more
            retrieved_at = utc_now()
            for raw in payload["items"]:
                if len(items) >= options.max_results or raw_seen >= 1000:
                    has_more = True
                    break
                raw_seen += 1
                try:
                    if not isinstance(raw, dict):
                        raise ValueError("Expected issue object.")
                    if raw.get("pull_request") is not None:
                        continue
                    path = urlsplit(str(raw.get("repository_url", ""))).path
                    _, separator, slug = path.rpartition("/repos/")
                    if not separator:
                        raise ValueError("Invalid issue repository URL.")
                    owner, repo = parse_repo_slug(slug)
                    record = GitHubIssueSearchHit.model_validate(
                        {**raw, "repository": f"{owner}/{repo}", "retrieved_at": retrieved_at}
                    )
                except ValueError:
                    incomplete_results = True
                    continue
                if not record.is_pull_request:
                    items.setdefault(record.id, record)
            if len(items) >= options.max_results or raw_seen >= 1000:
                break
    except GitHubClientError as exc:
        if not pages_fetched:
            raise
        errors.append(to_investigation_error(exc, component="github.issue_search"))
        has_more = True

    return GitHubIssueSearchResult(
        items=list(items.values()),
        pagination=GitHubPaginationInfo(
            per_page=per_page,
            page=max(1, pages_fetched),
            pages_fetched=pages_fetched,
            has_more=has_more or raw_seen < total_count,
            total_count=total_count,
            incomplete_results=incomplete_results or bool(errors),
        ),
        provider_cap_hit=total_count > 1000,
        errors=errors,
    )
