"""Integration and resilience tests for the asynchronous GitHub intelligence client."""

import asyncio
import base64
import os

import httpx
import pytest

from reexist.intelligence.github import (
    GitHubClient,
    GitHubConfig,
    GitHubRateLimitError,
    GitHubResponseError,
    GitHubTransport,
    collect_repository_snapshot,
)
from reexist.models import (
    ConfidenceLevel,
    InvestigationMode,
    InvestigationResult,
    InvestigationStatus,
    UnifiedVerdict,
    utc_now,
)


async def _noop_sleep(_: float) -> None:
    return None


@pytest.mark.integration
async def test_full_snapshot_integrates_with_investigation_result() -> None:
    """End-to-end mocked GitHub snapshot feeds cleanly into InvestigationResult."""
    readme_b64 = base64.b64encode(b"# Dormant Tool\n").decode("ascii")
    lic_b64 = base64.b64encode(b"MIT License").decode("ascii")

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path == "/repos/org/dormant":
            return httpx.Response(
                200,
                json={
                    "id": 101,
                    "name": "dormant",
                    "full_name": "org/dormant",
                    "owner": {"login": "org"},
                    "html_url": "https://github.com/org/dormant",
                    "language": "Python",
                    "default_branch": "main",
                    "created_at": "2020-01-01T00:00:00Z",
                    "updated_at": "2024-01-01T00:00:00Z",
                    "pushed_at": "2023-05-01T00:00:00Z",
                    "license": {"key": "mit", "name": "MIT License", "spdx_id": "MIT"},
                },
            )
        if path == "/repos/org/dormant/commits":
            return httpx.Response(
                200,
                json=[
                    {
                        "sha": "abc1234def5678",
                        "html_url": "https://github.com/org/dormant/commit/abc1234def5678",
                        "commit": {
                            "message": "chore: release 0.2.0",
                            "author": {"name": "Maintainer", "date": "2023-05-01T00:00:00Z"},
                        },
                    }
                ],
            )
        if path == "/repos/org/dormant/releases":
            return httpx.Response(200, json=[])
        if path == "/repos/org/dormant/issues":
            return httpx.Response(
                200,
                json=[
                    {
                        "id": 5,
                        "number": 12,
                        "title": "Python 3.12 support?",
                        "state": "open",
                        "html_url": "https://github.com/org/dormant/issues/12",
                        "comments": 3,
                        "created_at": "2025-01-01T00:00:00Z",
                        "updated_at": "2025-01-02T00:00:00Z",
                    }
                ],
            )
        if path == "/repos/org/dormant/git/trees/main":
            return httpx.Response(
                200,
                json={
                    "sha": "9999999",
                    "truncated": False,
                    "tree": [
                        {
                            "path": "pyproject.toml",
                            "mode": "100644",
                            "type": "blob",
                            "sha": "1111111",
                            "size": 100,
                        }
                    ],
                },
            )
        if path == "/repos/org/dormant/readme":
            return httpx.Response(
                200,
                json={
                    "name": "README.md",
                    "path": "README.md",
                    "sha": "2222222",
                    "size": 15,
                    "type": "file",
                    "encoding": "base64",
                    "content": readme_b64,
                },
            )
        if path == "/repos/org/dormant/license":
            return httpx.Response(
                200,
                json={
                    "name": "LICENSE",
                    "path": "LICENSE",
                    "sha": "3333333",
                    "size": 11,
                    "encoding": "base64",
                    "content": lic_b64,
                    "license": {"key": "mit", "name": "MIT License", "spdx_id": "MIT"},
                },
            )
        return httpx.Response(404)

    async with GitHubClient(http_transport=httpx.MockTransport(handler)) as client:
        snapshot = await collect_repository_snapshot(
            client,
            "org/dormant",
            investigation_id="inv-int-001",
        )

    assert snapshot.provenance.is_complete is True
    assert snapshot.partial_info.is_partial is False
    assert len(snapshot.evidence) == 3

    result = InvestigationResult(
        investigation_id="inv-int-001",
        request_id="req-int-001",
        mode=InvestigationMode.AFTERLIFE,
        status=InvestigationStatus.COMPLETED,
        summary="Collected complete GitHub intelligence snapshot.",
        verdict=UnifiedVerdict.INVESTIGATE,
        confidence=ConfidenceLevel.MODERATE,
        evidence=snapshot.evidence,
        started_at=snapshot.provenance.retrieved_at,
        completed_at=utc_now(),
    )
    restored = InvestigationResult.model_validate_json(result.model_dump_json())
    assert len(restored.evidence) == 3


@pytest.mark.integration
async def test_resilience_primary_rate_limit_malformed_json_and_concurrency() -> None:
    """Client handles primary rate limits, malformed JSON, and bounded concurrency."""
    active = 0
    max_observed_active = 0

    async def concurrent_handler(request: httpx.Request) -> httpx.Response:
        nonlocal active, max_observed_active
        active += 1
        max_observed_active = max(max_observed_active, active)
        await asyncio.sleep(0.01)
        active -= 1

        if request.url.path == "/repos/org/rate-limited":
            return httpx.Response(
                403,
                headers={"x-ratelimit-remaining": "0", "x-ratelimit-reset": "9999999999"},
                json={"message": "API rate limit exceeded"},
            )
        if request.url.path == "/repos/org/malformed":
            return httpx.Response(200, content=b"{not-valid-json")
        return httpx.Response(
            200,
            json={
                "id": 1,
                "name": "ok",
                "full_name": "org/ok",
                "owner": {"login": "org"},
                "html_url": "https://github.com/org/ok",
                "default_branch": "main",
                "created_at": "2024-01-01T00:00:00Z",
                "updated_at": "2024-01-01T00:00:00Z",
            },
        )

    config = GitHubConfig(max_concurrent_requests=2, max_retries=0, request_budget=10)
    transport = GitHubTransport(
        config,
        http_transport=httpx.MockTransport(concurrent_handler),
        sleep_fn=_noop_sleep,
        clock_fn=lambda: 0.0,
    )
    async with GitHubClient(config, transport=transport) as client:
        repos = await asyncio.gather(
            client.get_repository("org/ok"),
            client.get_repository("org/ok"),
            client.get_repository("org/ok"),
            client.get_repository("org/ok"),
        )
        assert len(repos) == 4
        assert max_observed_active <= 2

        with pytest.raises(GitHubRateLimitError):
            await client.get_repository("org/rate-limited")

        with pytest.raises(GitHubResponseError):
            await client.get_repository("org/malformed")


@pytest.mark.integration
@pytest.mark.skipif(
    os.getenv("REEXIST_RUN_LIVE_GITHUB_TESTS") != "1",
    reason="Optional live GitHub smoke test disabled (set REEXIST_RUN_LIVE_GITHUB_TESTS=1).",
)
async def test_optional_live_public_repository_smoke() -> None:
    """Optional live smoke test against a public GitHub repository."""
    config = GitHubConfig.from_env()
    async with GitHubClient(config) as client:
        repo = await client.get_repository("octocat/Hello-World")
        assert repo.full_name == "octocat/Hello-World"
