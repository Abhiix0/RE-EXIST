"""Integration tests for HistoricalArchaeologyService."""

import base64

import httpx
import pytest

from reexist.afterlife.history import HistoricalArchaeologyService
from reexist.intelligence.github import GitHubClient, GitHubConfig


@pytest.mark.integration
async def test_historical_archaeology_service_combines_sources_and_preserves_partial() -> None:
    """Combines timeline, lifecycle, and forks while preserving partial results on errors."""
    readme_b64 = base64.b64encode(
        b"# Tool\n\nA local Python lint helper.\n\nNo longer maintained.\n"
    ).decode("ascii")

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path == "/repos/org/tool":
            return httpx.Response(
                200,
                json={
                    "id": 1,
                    "name": "tool",
                    "full_name": "org/tool",
                    "owner": {"login": "org"},
                    "html_url": "https://github.com/org/tool",
                    "default_branch": "main",
                    "created_at": "2020-01-01T00:00:00Z",
                    "updated_at": "2024-01-01T00:00:00Z",
                    "pushed_at": "2022-06-01T00:00:00Z",
                },
            )
        if path == "/repos/org/tool/commits":
            return httpx.Response(
                200,
                json=[
                    {
                        "sha": "1234567abcdef",
                        "commit": {
                            "message": "init",
                            "author": {"name": "Dev", "date": "2020-01-02T00:00:00Z"},
                        },
                    }
                ],
            )
        if path == "/repos/org/tool/releases":
            return httpx.Response(200, json=[])
        if path == "/repos/org/tool/issues":
            return httpx.Response(200, json=[])
        if path == "/repos/org/tool/forks":
            return httpx.Response(503, json={"message": "unavailable"})
        if path == "/repos/org/tool/readme":
            return httpx.Response(
                200,
                json={
                    "name": "README.md",
                    "path": "README.md",
                    "sha": "1111111",
                    "size": 50,
                    "type": "file",
                    "encoding": "base64",
                    "content": readme_b64,
                },
            )
        return httpx.Response(404)

    async with GitHubClient(
        GitHubConfig(max_retries=0),
        http_transport=httpx.MockTransport(handler),
    ) as client:
        service = HistoricalArchaeologyService(client)
        assessment = await service.assess("org/tool", investigation_id="inv-ha-01")

    assert assessment.partial_info.is_partial is True
    assert "forks" in assessment.partial_info.incomplete_stages
    assert len(assessment.timeline.events) == 2
    assert assessment.lifecycle.stated_purpose == "A local Python lint helper."
    assert assessment.lifecycle.lifecycle_extracts
    assert len(assessment.errors) == 1
