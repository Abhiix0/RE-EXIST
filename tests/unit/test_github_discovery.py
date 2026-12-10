"""Unit tests for GitHub repository discovery operations."""

import httpx
import pytest

from reexist.intelligence.github import (
    GitHubBudgetExhaustedError,
    GitHubClient,
    GitHubConfig,
    GitHubNotFoundError,
    GitHubQueryError,
)


def _repo_payload(repo_id: int, full_name: str) -> dict[str, object]:
    owner, name = full_name.split("/")
    return {
        "id": repo_id,
        "name": name,
        "full_name": full_name,
        "owner": {"login": owner},
        "description": f"Description for {full_name}",
        "html_url": f"https://github.com/{full_name}",
        "language": "Python",
        "topics": ["devtools"],
        "default_branch": "main",
        "created_at": "2021-01-01T00:00:00Z",
        "updated_at": "2024-01-01T00:00:00Z",
        "pushed_at": "2023-06-01T00:00:00Z",
        "stargazers_count": 100,
        "forks_count": 10,
        "open_issues_count": 4,
    }


@pytest.mark.unit
async def test_search_repositories_paginates_and_preserves_incomplete_flag() -> None:
    """Search collects typed repositories across pages and surfaces incomplete_results."""

    def handler(request: httpx.Request) -> httpx.Response:
        if "page=2" in str(request.url):
            return httpx.Response(
                200,
                json={
                    "total_count": 5,
                    "incomplete_results": True,
                    "items": [_repo_payload(2, "org/repo-two")],
                },
            )
        return httpx.Response(
            200,
            json={
                "total_count": 5,
                "incomplete_results": False,
                "items": [_repo_payload(1, "org/repo-one")],
            },
            headers={
                "link": '<https://api.github.com/search/repositories?q=python&page=2>; rel="next"'
            },
        )

    async with GitHubClient(
        GitHubConfig(max_pages=2),
        http_transport=httpx.MockTransport(handler),
    ) as client:
        result = await client.search_repositories("language:python", sort="stars")

    assert result.total_count == 5
    assert result.incomplete_results is True
    assert [repo.full_name for repo in result.items] == ["org/repo-one", "org/repo-two"]
    assert result.pagination.pages_fetched == 2


@pytest.mark.unit
async def test_search_repositories_handles_empty_invalid_and_budget_exhausted() -> None:
    """Search handles empty results, rejects blank queries, and enforces budget."""

    def empty_handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={"total_count": 0, "incomplete_results": False, "items": []},
        )

    async with GitHubClient(
        GitHubConfig(request_budget=1),
        http_transport=httpx.MockTransport(empty_handler),
    ) as client:
        with pytest.raises(GitHubQueryError):
            await client.search_repositories("   ")

        empty = await client.search_repositories("nonexistent-topic-xyz")
        assert empty.total_count == 0
        assert empty.items == []

        with pytest.raises(GitHubBudgetExhaustedError):
            await client.search_repositories("another-query")


@pytest.mark.unit
async def test_get_repository_and_topics_success_and_inaccessible() -> None:
    """Repository metadata and topics work; 404 raises GitHubNotFoundError."""

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/repos/org/dormant":
            return httpx.Response(200, json=_repo_payload(10, "org/dormant"))
        if request.url.path == "/repos/org/dormant/topics":
            return httpx.Response(200, json={"names": ["cli", "python"]})
        return httpx.Response(404, json={"message": "Not Found"})

    async with GitHubClient(http_transport=httpx.MockTransport(handler)) as client:
        repo = await client.get_repository("org/dormant")
        topics = await client.get_repository_topics("org/dormant")
        assert repo.full_name == "org/dormant"
        assert topics == ["cli", "python"]

        with pytest.raises(GitHubNotFoundError):
            await client.get_repository("org/private-or-missing")

        with pytest.raises(ValueError):
            await client.get_repository("invalid-slug")
