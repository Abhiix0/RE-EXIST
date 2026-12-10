"""Unit tests for GitHub historical intelligence operations."""

from datetime import UTC, datetime

import httpx
import pytest

from reexist.intelligence.github import GitHubClient, GitHubConfig, GitHubNotFoundError


@pytest.mark.unit
async def test_list_commits_preserves_identifiers_and_handles_missing_author() -> None:
    """Commits preserve SHAs, timestamps, and missing GitHub author metadata."""

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.params.get("sha") == "main"
        return httpx.Response(
            200,
            json=[
                {
                    "sha": "1111111aaaaaa",
                    "html_url": "https://github.com/org/repo/commit/1111111aaaaaa",
                    "commit": {
                        "message": "feat: initial",
                        "author": {"name": "Alice", "date": "2023-05-01T10:00:00Z"},
                    },
                    "author": None,
                }
            ],
        )

    async with GitHubClient(http_transport=httpx.MockTransport(handler)) as client:
        commits = await client.list_commits(
            "org/repo",
            sha="main",
            since=datetime(2023, 1, 1, tzinfo=UTC),
        )

    assert len(commits) == 1
    assert commits[0].sha == "1111111aaaaaa"
    assert commits[0].author_login is None
    assert commits[0].authored_at == datetime(2023, 5, 1, 10, 0, tzinfo=UTC)


@pytest.mark.unit
async def test_list_commits_handles_empty_repository_409() -> None:
    """Empty GitHub repositories returning 409 yield an empty commit list."""

    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(409, json={"message": "Git Repository is empty."})

    async with GitHubClient(http_transport=httpx.MockTransport(handler)) as client:
        commits = await client.list_commits("org/empty-repo")
    assert commits == []


@pytest.mark.unit
async def test_list_releases_contributors_and_forks() -> None:
    """Releases, contributors (including 204 empty), and forks return bounded typed lists."""

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path == "/repos/org/repo/releases":
            return httpx.Response(
                200,
                json=[
                    {
                        "id": 1,
                        "tag_name": "v0.1.0",
                        "name": "Initial",
                        "created_at": "2022-01-01T00:00:00Z",
                        "published_at": "2022-01-02T00:00:00Z",
                        "html_url": "https://github.com/org/repo/releases/tag/v0.1.0",
                    }
                ],
            )
        if path.endswith("/contributors"):
            return httpx.Response(204)
        if path.endswith("/forks"):
            return httpx.Response(
                200,
                json=[
                    {
                        "id": 50,
                        "full_name": "forker/repo",
                        "owner": {"login": "forker"},
                        "html_url": "https://github.com/forker/repo",
                        "created_at": "2024-01-01T00:00:00Z",
                        "updated_at": "2024-02-01T00:00:00Z",
                        "pushed_at": "2024-02-01T00:00:00Z",
                        "default_branch": "main",
                    }
                ],
            )
        return httpx.Response(404)

    async with GitHubClient(
        GitHubConfig(max_pages=1),
        http_transport=httpx.MockTransport(handler),
    ) as client:
        releases = await client.list_releases("org/repo")
        contributors = await client.list_contributors("org/repo")
        forks = await client.list_forks("org/repo", sort="stargazers")

        assert len(releases) == 1
        assert releases[0].tag_name == "v0.1.0"
        assert contributors == []
        assert len(forks) == 1
        assert forks[0].owner_login == "forker"

        with pytest.raises(GitHubNotFoundError):
            await client.list_releases("org/inaccessible")
