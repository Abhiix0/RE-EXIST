"""REST Search contract tests for the typed cross-repository issue interface."""

from datetime import date

import httpx
import pytest

from reexist.intelligence.github import (
    GitHubClient,
    GitHubConfig,
    GitHubIssueSearchOptions,
    GitHubQueryError,
    GitHubRateLimitError,
)


def _issue(repo: str, item_id: int, *, pull_request: bool = False) -> dict[str, object]:
    data: dict[str, object] = {
        "id": item_id,
        "number": 1,
        "title": "Compatibility",
        "body": "Requires newer Python.",
        "state": "open",
        "created_at": "2025-01-01T00:00:00Z",
        "updated_at": "2025-01-01T00:00:00Z",
        "repository_url": f"https://api.github.com/repos/{repo}",
        "html_url": f"https://github.com/{repo}/issues/1",
        "comments": 3,
    }
    if pull_request:
        data["pull_request"] = {"url": "https://api.github.com/repos/demo/example/pulls/1"}
    return data


@pytest.mark.parametrize("budget", [1, 2])
async def test_search_issues_filters_prs_and_preserves_partial_pages(budget: int) -> None:
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(str(request.url))
        if len(calls) == 1:
            assert request.url.path == "/search/issues"
            assert request.url.params["q"] == (
                'compatibility is:issue language:"Python" state:open '
                'label:"bug" created:>=2025-01-01'
            )
            return httpx.Response(
                200,
                json={
                    "total_count": 1001,
                    "incomplete_results": False,
                    "items": [_issue("org/first", 1), _issue("org/first", 2, pull_request=True)],
                },
                headers={"Link": '<https://api.github.com/search/issues?page=2>; rel="next"'},
            )
        return httpx.Response(
            200,
            json={
                "total_count": 1001,
                "incomplete_results": True,
                "items": [_issue("org/second", 3)],
            },
        )

    async with GitHubClient(
        GitHubConfig(request_budget=budget), http_transport=httpx.MockTransport(handler)
    ) as client:
        result = await client.search_issues(
            "compatibility",
            options=GitHubIssueSearchOptions(
                language="Python",
                state="open",
                labels=["bug"],
                created_from=date(2025, 1, 1),
                max_pages=2,
            ),
        )

    assert len(calls) == budget
    assert [hit.repository for hit in result.items] == ["org/first", "org/second"][:budget]
    assert result.items[0].body == "Requires newer Python."
    assert result.items[0].retrieved_at.tzinfo is not None
    assert result.pagination.incomplete_results
    assert result.provider_cap_hit
    assert result.pagination.has_more
    assert [error.code for error in result.errors] == (
        ["GITHUB_BUDGET_EXHAUSTED"] if budget == 1 else []
    )


@pytest.mark.parametrize(
    ("status", "error"), [(422, GitHubQueryError), (429, GitHubRateLimitError)]
)
async def test_search_issues_reports_first_page_errors(status: int, error: type[Exception]) -> None:
    async with GitHubClient(
        GitHubConfig(max_retries=0),
        http_transport=httpx.MockTransport(
            lambda request: httpx.Response(status, headers={"X-RateLimit-Resource": "search"})
        ),
    ) as client:
        with pytest.raises(error):
            await client.search_issues("compatibility")
        with pytest.raises(GitHubQueryError):
            await client.search_issues(" ")
        assert client.requests_used == 1
