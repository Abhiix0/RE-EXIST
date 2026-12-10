"""Mocked wire contract and authorization boundaries for Discussions."""

import json

import httpx
import pytest
from pydantic import AnyHttpUrl, SecretStr

from reexist.intelligence.github import GitHubConfig, GitHubDiscussionsClient
from reexist.tools.budget import RequestBudgetTracker

_DISCUSSION = {
    "id": "D_1",
    "number": 3,
    "title": "Compatibility",
    "body": "Observed behavior",
    "url": "https://github.com/org/tool/discussions/3",
    "createdAt": "2025-01-01T00:00:00Z",
    "updatedAt": "2025-01-02T00:00:00Z",
}


async def test_discussions_and_comments_paginate_with_fixed_queries_and_shared_budget() -> None:
    documents: list[str] = []
    tracker = RequestBudgetTracker(max_requests=5)
    await tracker.consume(component="another_provider")
    injected_cursor = "mutation { forbidden }"

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "POST"
        assert str(request.url) == "https://api.github.com/graphql"
        assert request.headers["authorization"] == "Bearer fixture-token"
        payload = json.loads(request.content)
        document, variables = payload["query"], payload["variables"]
        assert document.startswith("query ")
        assert "mutation" not in document
        documents.append(document)
        assert variables["owner"] == "org"
        assert variables["repo"] == "tool"
        conn = {
            "nodes": [_DISCUSSION, None] if variables.get("after") is None else [_DISCUSSION],
            "pageInfo": {
                "hasNextPage": variables.get("after") is None,
                "endCursor": injected_cursor,
            },
        }
        nested = (
            {"discussion": {"comments": conn}}
            if document.startswith("query DiscussionComments")
            else {"discussions": conn}
        )
        return httpx.Response(
            200,
            json={
                "data": {
                    "repository": {"hasDiscussionsEnabled": True, **nested},
                    "rateLimit": {"cost": 1, "remaining": 10},
                },
                "errors": [{"message": "Internal detail"}]
                if variables.get("after") is None
                else [],
            },
        )

    async with GitHubDiscussionsClient(
        GitHubConfig(token=SecretStr("fixture-token")),
        budget_tracker=tracker,
        http_transport=httpx.MockTransport(handler),
    ) as client:
        first = await client.list_discussions("org/tool")
        second = await client.list_discussions("org/tool", cursor=first.next_cursor)
        comments = await client.list_discussion_comments("org/tool", 3)
        last = await client.list_discussion_comments("org/tool", 3, cursor=comments.next_cursor)
        exhausted = await client.get_discussion("org/tool", 3)

    assert first.items[0].title == "Compatibility"
    assert first.model_dump()["items"][0]["title"] == "Compatibility"
    assert first.errors == ["GRAPHQL_QUERY_ERROR", "GRAPHQL_INCOMPLETE_NODE"]
    assert first.rate_limit_cost == 1
    assert second.next_cursor is None
    assert comments.items[0].body == "Observed behavior"
    assert last.next_cursor is None
    assert documents[0] == documents[1]
    assert documents[2] == documents[3]
    assert exhausted.errors == ["REQUEST_BUDGET_EXHAUSTED"]
    assert tracker.requests_used == 5


@pytest.mark.parametrize(
    ("config", "enabled"),
    [
        (GitHubConfig(), True),
        (GitHubConfig(token=SecretStr("fixture-token")), False),
        (
            GitHubConfig(
                token=SecretStr("fixture-token"), base_url=AnyHttpUrl("https://other.test")
            ),
            True,
        ),
    ],
)
async def test_discussions_declines_unavailable_configuration(
    config: GitHubConfig, enabled: bool
) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        pytest.fail("Unavailable Discussions capability must not send a request")

    async with GitHubDiscussionsClient(
        config, enabled=enabled, http_transport=httpx.MockTransport(handler)
    ) as client:
        result = await client.list_discussions("org/tool")
    assert result.availability == "unavailable"
    assert result.errors


@pytest.mark.parametrize(
    ("status", "expected"),
    [
        (401, "GRAPHQL_HTTP_401"),
        (403, "GRAPHQL_HTTP_403"),
        (429, "GRAPHQL_RATE_LIMITED"),
        (302, "HTTP_REDIRECT_REJECTED"),
    ],
)
async def test_discussions_handles_denial_and_never_redirects_credentials(
    status: int, expected: str
) -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        assert request.url.host == "api.github.com"
        return httpx.Response(status, headers={"Location": "https://other.test/"})

    async with GitHubDiscussionsClient(
        GitHubConfig(token=SecretStr("fixture-token")), http_transport=httpx.MockTransport(handler)
    ) as client:
        result = await client.get_discussion("org/tool", 3)
        if status == 429:
            again = await client.get_discussion("org/tool", 3)
            assert again.errors == [expected]
    assert result.errors == [expected]
    assert calls == 1
