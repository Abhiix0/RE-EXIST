"""Optional read-only GitHub Discussions operations."""

import asyncio
from collections.abc import Callable
from datetime import UTC, datetime
from enum import Enum
from types import TracebackType
from typing import Any, Literal, TypeVar

import httpx
from pydantic import AnyHttpUrl, AwareDatetime, Field, ValidationError

from reexist.intelligence.github.config import GitHubConfig
from reexist.intelligence.github.models import GitHubApiModel, parse_repo_slug
from reexist.models import ReexistBaseModel, utc_now
from reexist.tools.budget import RequestBudgetTracker
from reexist.tools.http import HttpTransportConfig, HttpTransportError, SharedHttpTransport

_ENDPOINT = "https://api.github.com/graphql"
_DISCUSSION = "id number title body url createdAt updatedAt"
_COMMENT = "id body url createdAt updatedAt"
_PAGE = "pageInfo { hasNextPage endCursor }"
_RATE = "rateLimit { cost remaining resetAt }"


class _Operation(Enum):
    DISCUSSIONS = (
        "query Discussions($owner:String!, $repo:String!, $first:Int!, $after:String) {"
        " repository(owner:$owner,name:$repo) { hasDiscussionsEnabled"
        f" discussions(first:$first,after:$after) {{ nodes {{ {_DISCUSSION} }} {_PAGE} }} }}"
        f" {_RATE} }}"
    )
    DISCUSSION = (
        "query Discussion($owner:String!, $repo:String!, $number:Int!) {"
        " repository(owner:$owner,name:$repo) { hasDiscussionsEnabled"
        f" discussion(number:$number) {{ {_DISCUSSION} }} }} {_RATE} }}"
    )
    COMMENTS = (
        "query DiscussionComments($owner:String!, $repo:String!, $number:Int!,"
        " $first:Int!, $after:String) {"
        " repository(owner:$owner,name:$repo) { hasDiscussionsEnabled"
        " discussion(number:$number) {"
        f" comments(first:$first,after:$after) {{ nodes {{ {_COMMENT} }} {_PAGE} }} }} }}"
        f" {_RATE} }}"
    )


class GitHubDiscussionComment(GitHubApiModel):
    """Read-only discussion comment and source identity."""

    id: str
    body: str | None = None
    url: AnyHttpUrl
    created_at: AwareDatetime = Field(alias="createdAt")
    updated_at: AwareDatetime = Field(alias="updatedAt")


class GitHubDiscussion(GitHubDiscussionComment):
    """Read-only discussion record."""

    number: int = Field(ge=1)
    title: str


_Item = TypeVar("_Item", bound=GitHubDiscussionComment)


class GitHubDiscussionPage[DiscussionItem: GitHubDiscussionComment](ReexistBaseModel):
    """A bounded page with explicit availability and partial-result information."""

    repository: str
    availability: Literal["available", "unavailable", "failed"] = "available"
    items: list[DiscussionItem] = Field(default_factory=list)
    retrieved_at: AwareDatetime | None = None
    next_cursor: str | None = None
    errors: list[str] = Field(default_factory=list)
    rate_limit_cost: int | None = None
    rate_limit_remaining: int | None = None


class GitHubDiscussionsClient:
    """Read GitHub.com Discussions with fixed query documents and an explicit token."""

    def __init__(
        self,
        config: GitHubConfig | None = None,
        *,
        enabled: bool = True,
        budget_tracker: RequestBudgetTracker | None = None,
        http_transport: httpx.AsyncBaseTransport | None = None,
        accept_response_bytes: Callable[[int], bool] | None = None,
    ) -> None:
        self._config = config or GitHubConfig()
        self._enabled = enabled
        self._budget_tracker = budget_tracker or RequestBudgetTracker(self._config.request_budget)
        self._transport = SharedHttpTransport(
            HttpTransportConfig(
                timeout_seconds=self._config.timeout_seconds,
                max_response_bytes=self._config.max_response_bytes,
                user_agent=self._config.user_agent,
            ),
            budget_tracker=self._budget_tracker,
            accept_response_bytes=accept_response_bytes,
            http_transport=http_transport,
            component="github.discussions",
        )
        self._lock = asyncio.Lock()
        self._remaining: int | None = None
        self._reset_at: datetime | None = None
        self._attempts = 0

    async def __aenter__(self) -> "GitHubDiscussionsClient":
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        await self.aclose()

    async def aclose(self) -> None:
        """Close the shared transport owned by this client."""
        await self._transport.aclose()

    async def list_discussions(
        self, repository: str, *, page_size: int = 20, cursor: str | None = None
    ) -> GitHubDiscussionPage[GitHubDiscussion]:
        """Retrieve one bounded discussion page."""
        return await self._query(
            _Operation.DISCUSSIONS, repository, GitHubDiscussion, page_size=page_size, cursor=cursor
        )

    async def get_discussion(
        self, repository: str, number: int
    ) -> GitHubDiscussionPage[GitHubDiscussion]:
        """Retrieve a discussion by its repository-local number."""
        return await self._query(_Operation.DISCUSSION, repository, GitHubDiscussion, number=number)

    async def list_discussion_comments(
        self, repository: str, number: int, *, page_size: int = 20, cursor: str | None = None
    ) -> GitHubDiscussionPage[GitHubDiscussionComment]:
        """Retrieve one bounded page of top-level discussion comments."""
        return await self._query(
            _Operation.COMMENTS,
            repository,
            GitHubDiscussionComment,
            number=number,
            page_size=page_size,
            cursor=cursor,
        )

    async def _query(
        self,
        operation: _Operation,
        repository: str,
        record_type: type[_Item],
        *,
        number: int | None = None,
        page_size: int = 20,
        cursor: str | None = None,
    ) -> GitHubDiscussionPage[_Item]:
        if not isinstance(operation, _Operation):
            raise ValueError("Unsupported GitHub GraphQL operation.")
        owner, repo = parse_repo_slug(repository)
        if not 1 <= page_size <= 100 or (cursor is not None and len(cursor) > 2048):
            raise ValueError("Invalid discussion page bounds.")
        if operation is not _Operation.DISCUSSIONS and (number is None or not 1 <= number < 2**31):
            raise ValueError("Discussion number must be a positive GraphQL integer.")
        result: GitHubDiscussionPage[_Item] = GitHubDiscussionPage(repository=f"{owner}/{repo}")
        token = self._config.token
        if (
            not self._enabled
            or token is None
            or not self._config.is_authenticated
            or str(self._config.base_url) != "https://api.github.com/"
        ):
            result.availability = "unavailable"
            result.errors.append(
                "DISCUSSIONS_DISABLED" if not self._enabled else "GRAPHQL_CREDENTIALS_OR_ORIGIN"
            )
            return result

        variables: dict[str, str | int | None] = {"owner": owner, "repo": repo}
        if number is not None:
            variables["number"] = number
        if operation is not _Operation.DISCUSSION:
            variables.update(first=page_size, after=cursor)

        async with self._lock:
            if self._remaining == 0 and (self._reset_at is None or utc_now() < self._reset_at):
                result.availability = "failed"
                result.errors.append("GRAPHQL_RATE_LIMITED")
                result.rate_limit_remaining = 0
                return result
            if self._attempts >= self._config.request_budget:
                result.availability = "failed"
                result.errors.append("GITHUB_BUDGET_EXHAUSTED")
                return result
            try:
                response = await self._transport.request(
                    "POST",
                    _ENDPOINT,
                    headers={"Authorization": f"Bearer {token.get_secret_value()}"},
                    json_body={"query": operation.value, "variables": variables},
                    raise_for_status=False,
                )
            except HttpTransportError as exc:
                result.availability = "failed"
                result.errors.append(exc.code)
                return result
            finally:
                self._attempts += 1

            self._read_rate_headers(response)
            result.rate_limit_remaining = self._remaining
            if response.status_code != 200:
                limited = self._remaining == 0 or response.status_code == 429
                if limited:
                    self._remaining = 0
                    result.availability = "failed"
                    result.errors.append("GRAPHQL_RATE_LIMITED")
                else:
                    result.availability = (
                        "unavailable" if response.status_code in {401, 403, 404} else "failed"
                    )
                    result.errors.append(f"GRAPHQL_HTTP_{response.status_code}")
                return result

            result.retrieved_at = utc_now()
            self._read_result(response, operation, record_type, result)
            self._remaining = result.rate_limit_remaining
            if "GRAPHQL_RATE_LIMITED" in result.errors:
                self._remaining = 0
        return result

    def _read_rate_headers(self, response: httpx.Response) -> None:
        remaining = response.headers.get("x-ratelimit-remaining", "")
        reset = response.headers.get("x-ratelimit-reset", "")
        if remaining.isascii() and remaining.isdigit() and len(remaining) < 10:
            self._remaining = int(remaining)
        if reset.isascii() and reset.isdigit() and len(reset) <= 10:
            self._reset_at = datetime.fromtimestamp(int(reset), UTC)

    @staticmethod
    def _read_result(
        response: httpx.Response,
        operation: _Operation,
        record_type: type[_Item],
        result: GitHubDiscussionPage[_Item],
    ) -> None:
        try:
            payload: Any = response.json()
            if not isinstance(payload, dict):
                raise ValueError
            data = payload.get("data") or {}
            if not isinstance(data, dict):
                raise ValueError
        except ValueError:
            result.availability = "failed"
            result.errors.append("GRAPHQL_INVALID_RESPONSE")
            return
        raw_errors = payload.get("errors") or []
        if not isinstance(raw_errors, list):
            raw_errors = [None]
        for error in raw_errors:
            error_type = error.get("type") if isinstance(error, dict) else None
            code = (
                f"GRAPHQL_{error_type}"
                if error_type in ("FORBIDDEN", "NOT_FOUND", "RATE_LIMITED")
                else "GRAPHQL_QUERY_ERROR"
            )
            if code not in result.errors:
                result.errors.append(code)
        rate = data.get("rateLimit")
        if isinstance(rate, dict):
            cost, remaining = rate.get("cost"), rate.get("remaining")
            if type(cost) is int and cost >= 0:
                result.rate_limit_cost = cost
            if result.rate_limit_remaining is None and type(remaining) is int and remaining >= 0:
                result.rate_limit_remaining = remaining
        repository = data.get("repository")
        if not isinstance(repository, dict) or repository.get("hasDiscussionsEnabled") is False:
            result.availability = (
                "unavailable"
                if not result.errors
                or any(code in result.errors for code in ("GRAPHQL_NOT_FOUND", "GRAPHQL_FORBIDDEN"))
                else "failed"
            )
            if not result.errors:
                result.errors.append("DISCUSSIONS_UNAVAILABLE")
            return

        source = repository.get(
            "discussions" if operation is _Operation.DISCUSSIONS else "discussion"
        )
        if operation is _Operation.COMMENTS and isinstance(source, dict):
            source = source.get("comments")
        if not isinstance(source, dict):
            result.availability = "unavailable" if not result.errors else "failed"
            if not result.errors:
                result.errors.append("DISCUSSION_NOT_FOUND")
            return
        raw_items = [source] if operation is _Operation.DISCUSSION else source.get("nodes")
        if not isinstance(raw_items, list):
            result.errors.append("GRAPHQL_INVALID_CONNECTION")
            result.availability = "failed"
            return
        for item in raw_items:
            try:
                result.items.append(record_type.model_validate(item))
            except ValidationError:
                if "GRAPHQL_INCOMPLETE_NODE" not in result.errors:
                    result.errors.append("GRAPHQL_INCOMPLETE_NODE")
        page_info = source.get("pageInfo")
        if isinstance(page_info, dict) and page_info.get("hasNextPage"):
            cursor = page_info.get("endCursor")
            if isinstance(cursor, str) and 0 < len(cursor) <= 2048:
                result.next_cursor = cursor
            else:
                result.errors.append("GRAPHQL_INVALID_CURSOR")
