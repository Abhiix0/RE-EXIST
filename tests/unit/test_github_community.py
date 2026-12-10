"""Unit tests for GitHub community intelligence operations."""

import httpx
import pytest

from reexist.intelligence.github import GitHubClient, GitHubConfig


@pytest.mark.unit
async def test_list_issues_excludes_pull_requests_by_default() -> None:
    """Issues API excludes PR entries by default while preserving optional inclusion."""

    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json=[
                {
                    "id": 1,
                    "number": 10,
                    "title": "Real issue",
                    "body": "Untrusted user text",
                    "state": "open",
                    "html_url": "https://github.com/org/repo/issues/10",
                    "comments": 1,
                    "created_at": "2024-01-01T00:00:00Z",
                    "updated_at": "2024-01-02T00:00:00Z",
                },
                {
                    "id": 2,
                    "number": 11,
                    "title": "PR returned by issues endpoint",
                    "state": "open",
                    "html_url": "https://github.com/org/repo/pull/11",
                    "comments": 0,
                    "created_at": "2024-01-03T00:00:00Z",
                    "updated_at": "2024-01-04T00:00:00Z",
                    "pull_request": {"url": "https://api.github.com/repos/org/repo/pulls/11"},
                },
            ],
        )

    async with GitHubClient(http_transport=httpx.MockTransport(handler)) as client:
        issues_only = await client.list_issues("org/repo")
        with_prs = await client.list_issues("org/repo", include_pull_requests=True)

    assert [issue.number for issue in issues_only] == [10]
    assert [issue.number for issue in with_prs] == [10, 11]
    assert with_prs[1].is_pull_request is True


@pytest.mark.unit
async def test_list_issue_comments_and_pull_requests() -> None:
    """Issue comments and pull requests are retrieved with bounded pagination."""

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/repos/org/repo/issues/10/comments":
            return httpx.Response(
                200,
                json=[
                    {
                        "id": 99,
                        "body": "Still broken on 3.12",
                        "html_url": "https://github.com/org/repo/issues/10#issuecomment-99",
                        "user": None,
                        "created_at": "2025-02-01T00:00:00Z",
                        "updated_at": "2025-02-01T00:00:00Z",
                    }
                ],
            )
        if request.url.path == "/repos/org/repo/pulls":
            return httpx.Response(
                200,
                json=[
                    {
                        "id": 500,
                        "number": 11,
                        "title": "Add 3.12 support",
                        "state": "closed",
                        "html_url": "https://github.com/org/repo/pull/11",
                        "draft": False,
                        "merged_at": "2025-02-02T00:00:00Z",
                        "created_at": "2025-02-01T00:00:00Z",
                        "updated_at": "2025-02-02T00:00:00Z",
                        "closed_at": "2025-02-02T00:00:00Z",
                    }
                ],
            )
        return httpx.Response(404)

    async with GitHubClient(
        GitHubConfig(max_pages=1),
        http_transport=httpx.MockTransport(handler),
    ) as client:
        comments = await client.list_issue_comments("org/repo", 10)
        prs = await client.list_pull_requests("org/repo")

        assert len(comments) == 1
        assert comments[0].issue_number == 10
        assert comments[0].user is None
        assert len(prs) == 1
        assert prs[0].merged_at is not None

        with pytest.raises(ValueError):
            await client.list_issue_comments("org/repo", 0)
