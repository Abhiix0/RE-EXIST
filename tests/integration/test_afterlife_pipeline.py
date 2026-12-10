"""Complete mocked end-to-end integration tests for AfterlifePipeline."""

import asyncio
import base64
import json
from datetime import UTC, datetime, timedelta
from functools import partial
from pathlib import Path

import httpx
import pytest

from reexist.afterlife.demand import DemandStatus
from reexist.afterlife.investigation import (
    AfterlifePipeline,
    AfterlifeProgressEvent,
    open_investigation_pipeline,
)
from reexist.cli import commands
from reexist.cli.app import run_cli
from reexist.intelligence.github import GitHubClient, GitHubConfig
from reexist.intelligence.osv import OSVClient
from reexist.intelligence.pypi import PyPIClient
from reexist.memory import cache as memory_cache
from reexist.models import (
    FeasibilityStatus,
    InvestigationBudget,
    InvestigationMode,
    InvestigationRequest,
    InvestigationStatus,
    MaintenanceStatus,
    UnifiedVerdict,
    utc_now,
)


def _make_gh_transport(
    *,
    full_name: str = "org/tool",
    pushed_days_ago: int = 500,
    license_spdx: str | None = "MIT",
    readme_text: str = "# Tool\n\nA local Python CLI utility.\n",
    issues_payload: list[dict[str, object]] | None = None,
    releases_payload: list[dict[str, object]] | None = None,
    forks_payload: list[dict[str, object]] | None = None,
    fail_issues: bool = False,
    cancel_on_tree: bool = False,
    requested_paths: list[str] | None = None,
) -> httpx.MockTransport:
    now = datetime(2026, 12, 10, tzinfo=UTC)
    pyproject_b64 = base64.b64encode(
        b'[project]\nname = "tool"\nrequires-python = ">=3.9"\n'
        b'dependencies = ["requests==2.31.0"]\n'
    ).decode("ascii")
    readme_b64 = base64.b64encode(readme_text.encode("utf-8")).decode("ascii")
    lic_b64 = base64.b64encode(b"MIT License").decode("ascii")

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if requested_paths is not None:
            requested_paths.append(path)
        if path == f"/repos/{full_name}":
            return httpx.Response(
                200,
                json={
                    "id": 1,
                    "name": full_name.split("/")[1],
                    "full_name": full_name,
                    "owner": {"login": full_name.split("/")[0]},
                    "html_url": f"https://github.com/{full_name}",
                    "language": "Python",
                    "default_branch": "main",
                    "created_at": (now - timedelta(days=1500)).isoformat(),
                    "updated_at": (now - timedelta(days=30)).isoformat(),
                    "pushed_at": (now - timedelta(days=pushed_days_ago)).isoformat(),
                    "open_issues_count": len(issues_payload or []),
                    "license": (
                        {"key": license_spdx.lower(), "name": license_spdx, "spdx_id": license_spdx}
                        if license_spdx
                        else None
                    ),
                },
            )
        if path == f"/repos/{full_name}/commits":
            return httpx.Response(
                200,
                json=[
                    {
                        "sha": "1234567abcdef",
                        "commit": {
                            "message": "chore: release",
                            "author": {
                                "name": "Dev",
                                "date": (now - timedelta(days=pushed_days_ago)).isoformat(),
                            },
                        },
                    }
                ],
            )
        if path == f"/repos/{full_name}/releases":
            return httpx.Response(200, json=releases_payload or [])
        if path == f"/repos/{full_name}/issues":
            if fail_issues:
                return httpx.Response(503, json={"message": "unavailable"})
            return httpx.Response(200, json=issues_payload or [])
        if path == f"/repos/{full_name}/pulls":
            return httpx.Response(200, json=[])
        if path == f"/repos/{full_name}/forks":
            return httpx.Response(200, json=forks_payload or [])
        if path == f"/repos/{full_name}/readme":
            return httpx.Response(
                200,
                json={
                    "name": "README.md",
                    "path": "README.md",
                    "sha": "1111111",
                    "size": len(readme_text),
                    "type": "file",
                    "encoding": "base64",
                    "content": readme_b64,
                },
            )
        if path == f"/repos/{full_name}/git/trees/1234567abcdef":
            if cancel_on_tree:
                raise asyncio.CancelledError
            return httpx.Response(
                200,
                json={
                    "sha": "deadbeef",
                    "truncated": False,
                    "tree": [
                        {
                            "path": "pyproject.toml",
                            "mode": "100644",
                            "type": "blob",
                            "sha": "2222222",
                            "size": 90,
                        }
                    ],
                },
            )
        if path == f"/repos/{full_name}/contents/pyproject.toml":
            assert request.url.params.get("ref") == "1234567abcdef"
            return httpx.Response(
                200,
                json={
                    "name": "pyproject.toml",
                    "path": "pyproject.toml",
                    "sha": "2222222",
                    "size": 90,
                    "type": "file",
                    "encoding": "base64",
                    "content": pyproject_b64,
                },
            )
        if path == f"/repos/{full_name}/license":
            if not license_spdx:
                return httpx.Response(404)
            return httpx.Response(
                200,
                json={
                    "name": "LICENSE",
                    "path": "LICENSE",
                    "sha": "3333333",
                    "size": 11,
                    "encoding": "base64",
                    "content": lic_b64,
                    "license": {
                        "key": license_spdx.lower(),
                        "name": license_spdx,
                        "spdx_id": license_spdx,
                    },
                },
            )
        return httpx.Response(404)

    return httpx.MockTransport(handler)


@pytest.mark.integration
async def test_pipeline_dormant_with_surviving_demand_and_vulnerable_deps() -> None:
    """Full end-to-end investigation of a dormant repo with demand and OSV advisories."""
    now = datetime(2026, 12, 10, tzinfo=UTC)
    issues = [
        {
            "id": i,
            "number": i,
            "title": "Python 3.12 compatibility fails",
            "state": "open",
            "html_url": f"https://github.com/org/tool/issues/{i}",
            "user": {"id": 10 + i, "login": f"user{i}"},
            "created_at": (now - timedelta(days=30)).isoformat(),
            "updated_at": (now - timedelta(days=10)).isoformat(),
        }
        for i in range(1, 3)
    ]

    def osv_handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        if body["package"]["name"] == "requests":
            return httpx.Response(
                200,
                json={"vulns": [{"id": "GHSA-req-1", "summary": "Proxy leak"}]},
            )
        return httpx.Response(200, json={})

    def pypi_handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "info": {
                    "name": "tool",
                    "version": "1.0.0",
                    "requires_python": ">=3.9",
                    "project_urls": {"Source": "https://github.com/org/tool"},
                },
                "releases": {"1.0.0": [{"upload_time_iso_8601": "2024-01-01T00:00:00Z"}]},
            },
        )

    events: list[AfterlifeProgressEvent] = []
    req = InvestigationRequest(
        mode=InvestigationMode.AFTERLIFE,
        objective="Evaluate org/tool for revival",
        target_repository="org/tool",
    )
    async with (
        GitHubClient(http_transport=_make_gh_transport(issues_payload=issues)) as gh,
        PyPIClient(http_transport=httpx.MockTransport(pypi_handler)) as pypi,
        OSVClient(http_transport=httpx.MockTransport(osv_handler)) as osv,
    ):
        pipeline = AfterlifePipeline(gh, pypi_client=pypi, osv_client=osv)
        detailed = await pipeline.run_detailed(req, on_progress=events.append)
        shared = await pipeline.investigate(req)

    assert len(events) >= 4
    report = detailed.candidate_reports[0]
    assert report.dormancy is not None
    assert report.dormancy.status == MaintenanceStatus.POTENTIALLY_DORMANT
    assert report.demand is not None
    assert report.demand.status == DemandStatus.DEMONSTRATED
    assert report.vulnerabilities is not None
    assert report.vulnerabilities.security_risks
    assert shared.status == InvestigationStatus.COMPLETED
    assert shared.opportunity_score is None
    assert shared.evidence


@pytest.mark.integration
async def test_pipeline_stable_successor_and_license_blocker_scenarios() -> None:
    """Verifies stable project, maintained successor, and missing-license blocker."""
    now = datetime(2026, 12, 10, tzinfo=UTC)
    stable_releases = [
        {
            "id": i,
            "tag_name": f"v1.{i}.0",
            "created_at": (now - timedelta(days=800 - i * 30)).isoformat(),
            "html_url": f"https://github.com/org/stable/releases/tag/v1.{i}.0",
        }
        for i in range(1, 4)
    ]
    req_stable = InvestigationRequest(
        mode=InvestigationMode.AFTERLIFE,
        objective="Check org/stable",
        target_repository="org/stable",
    )
    async with GitHubClient(
        http_transport=_make_gh_transport(
            full_name="org/stable",
            pushed_days_ago=600,
            releases_payload=stable_releases,
            readme_text="# Stable\n\nFeature-complete library.\n",
        )
    ) as gh:
        out_stable = await AfterlifePipeline(gh).run_detailed(req_stable)
    assert out_stable.candidate_reports[0].dormancy is not None
    assert out_stable.candidate_reports[0].dormancy.status == MaintenanceStatus.STABLE_COMPLETE

    # Maintained successor
    forks = [
        {
            "id": 99,
            "full_name": "neworg/tool",
            "owner": {"login": "neworg"},
            "html_url": "https://github.com/neworg/tool",
            "created_at": (now - timedelta(days=200)).isoformat(),
            "updated_at": (now - timedelta(days=5)).isoformat(),
            "pushed_at": (now - timedelta(days=5)).isoformat(),
            "default_branch": "main",
        }
    ]
    req_succ = InvestigationRequest(
        mode=InvestigationMode.AFTERLIFE,
        objective="Check successor",
        target_repository="org/tool",
    )
    async with GitHubClient(http_transport=_make_gh_transport(forks_payload=forks)) as gh:
        shared_succ = await AfterlifePipeline(gh).investigate(req_succ)
    assert shared_succ.alternatives
    assert shared_succ.alternatives[0].name == "neworg/tool"

    # License blocker
    async with GitHubClient(http_transport=_make_gh_transport(license_spdx=None)) as gh:
        shared_nolic = await AfterlifePipeline(gh).investigate(req_succ)
    assert shared_nolic.feasibility is not None
    assert shared_nolic.feasibility.status == FeasibilityStatus.INFEASIBLE
    assert shared_nolic.verdict in {UnifiedVerdict.PASS, UnifiedVerdict.REIMAGINE}


@pytest.mark.integration
async def test_pipeline_partial_failure_budget_exhaustion_and_cancellation() -> None:
    """Preserves partial findings on failure/budget exhaustion and propagates cancellation."""
    req = InvestigationRequest(
        mode=InvestigationMode.AFTERLIFE,
        objective="Check resilience",
        target_repository="org/tool",
        budget=InvestigationBudget(max_requests=4),
    )
    async with GitHubClient(
        GitHubConfig(max_retries=0, request_budget=4),
        http_transport=_make_gh_transport(fail_issues=True),
    ) as gh:
        shared_partial = await AfterlifePipeline(gh).investigate(req)
    assert shared_partial.status == InvestigationStatus.PARTIAL
    assert shared_partial.errors

    async with GitHubClient(
        http_transport=_make_gh_transport(cancel_on_tree=True),
    ) as gh:
        with pytest.raises(asyncio.CancelledError):
            await AfterlifePipeline(gh).investigate(req)


@pytest.mark.integration
async def test_composed_pipeline_preserves_discovery_evidence_when_retry_uses_final_slot() -> None:
    requests: list[str] = []
    delegate = _make_gh_transport()

    async def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request.url.path)
        if len(requests) == 1:
            return httpx.Response(429, headers={"Retry-After": "0"})
        return await delegate.handle_async_request(request)

    request = InvestigationRequest(
        mode=InvestigationMode.AFTERLIFE,
        objective="Check partial evidence",
        target_repository="org/tool",
        budget=InvestigationBudget(max_requests=2),
    )
    async with open_investigation_pipeline(
        request,
        github=GitHubConfig(max_retries=1),
        transport_factory=lambda provider: httpx.MockTransport(handler),
    ) as pipeline:
        result = await pipeline.investigate(request)

    assert requests == ["/repos/org/tool", "/repos/org/tool"]
    assert result.status == InvestigationStatus.PARTIAL
    assert result.partial_info.budget_exhausted
    assert result.evidence


@pytest.mark.integration
@pytest.mark.parametrize("osv_mode", ["enabled", "disabled", "failed"])
def test_cli_uses_provider_composition(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    osv_mode: str,
) -> None:
    opened: list[str] = []
    requests: list[tuple[str, str]] = []
    github_requests: list[str] = []

    def transport_factory(provider: str) -> httpx.MockTransport:
        opened.append(provider)
        if provider == "github":
            return _make_gh_transport(requested_paths=github_requests)

        def handler(request: httpx.Request) -> httpx.Response:
            requests.append((provider, request.url.path))
            if provider == "pypi":
                return httpx.Response(200, json={"info": {"name": "requests", "version": "2.32.0"}})
            if provider == "depsdev":
                return httpx.Response(
                    200,
                    json={
                        "nodes": [
                            {
                                "versionKey": {
                                    "system": "PYPI",
                                    "name": "requests",
                                    "version": "2.31.0",
                                },
                                "relation": "SELF",
                            },
                            {
                                "versionKey": {
                                    "system": "PYPI",
                                    "name": "urllib3",
                                    "version": "2.0.0",
                                },
                                "relation": "DIRECT",
                            },
                        ]
                    },
                )
            if osv_mode == "failed":
                return httpx.Response(403)
            return httpx.Response(200, json={"vulns": [{"id": "GHSA-fixture"}]})

        return httpx.MockTransport(handler)

    monkeypatch.setattr(
        commands,
        "open_investigation_pipeline",
        partial(open_investigation_pipeline, transport_factory=transport_factory),
    )
    args = ["afterlife", "investigate", "org/tool", "--json", "--no-save"]
    if osv_mode == "disabled":
        args += ["--disable-provider", "osv"]
    assert run_cli(args, github_config=GitHubConfig()) == 0
    result = json.loads(capsys.readouterr().out)

    assert {"github", "pypi", "depsdev"} <= set(opened)
    assert ("osv" in opened) == (osv_mode != "disabled")
    assert ("pypi", "/pypi/requests/json") in requests
    assert (
        "depsdev",
        "/v3/systems/pypi/packages/requests/versions/2.31.0:dependencies",
    ) in requests
    assert any(record["source_type"] == "deps_dev" for record in result["evidence"])
    evidence_ids = {record["evidence_id"] for record in result["evidence"]}
    assert len(evidence_ids) == len(result["evidence"])
    assert {ref["evidence_id"] for ref in result["feasibility"]["evidence_refs"]} <= evidence_ids
    assert all(
        record["investigation_id"] == result["investigation_id"] for record in result["evidence"]
    )
    for endpoint in ("commits", "issues", "readme"):
        assert github_requests.count(f"/repos/org/tool/{endpoint}") == 1
    assert (("osv", "/v1/query") in requests) == (osv_mode != "disabled")
    if osv_mode == "failed":
        assert result["status"] == "partial"
        assert any(error["code"] == "OSV_QUERY_ERROR" for error in result["errors"])
        assert result["evidence"]
    else:
        assert result["status"] == "completed"
        if osv_mode == "enabled":
            assert any("GHSA-fixture" in record["claim"] for record in result["evidence"])


@pytest.mark.integration
def test_cli_persists_research_cache_and_keeps_retrieval_time(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    depsdev_requests: list[str | None] = []

    def transport_factory(provider: str) -> httpx.MockTransport:
        if provider == "github":
            return _make_gh_transport()

        def handler(request: httpx.Request) -> httpx.Response:
            assert provider == "depsdev"
            etag = request.headers.get("if-none-match")
            depsdev_requests.append(etag)
            if etag == '"fixture"':
                return httpx.Response(304)
            return httpx.Response(
                200,
                headers={"etag": '"fixture"'},
                json={
                    "nodes": [
                        {
                            "versionKey": {
                                "system": "PYPI",
                                "name": "requests",
                                "version": "2.31.0",
                            },
                            "relation": "SELF",
                        }
                    ]
                },
            )

        return httpx.MockTransport(handler)

    monkeypatch.setattr(
        commands,
        "open_investigation_pipeline",
        partial(open_investigation_pipeline, transport_factory=transport_factory),
    )
    args = [
        "--db-path",
        str(tmp_path / "investigation.sqlite3"),
        "afterlife",
        "investigate",
        "org/tool",
        "--json",
        "--disable-provider",
        "pypi",
        "--disable-provider",
        "osv",
    ]

    def run(extra: str | None = None) -> dict[str, str]:
        assert run_cli(args + ([extra] if extra else []), github_config=GitHubConfig()) == 0
        result = json.loads(capsys.readouterr().out)
        return next(record for record in result["evidence"] if record["source_type"] == "deps_dev")

    original = run()
    cached = run()
    assert depsdev_requests == [None]
    assert original["retrieved_at"] == cached["retrieved_at"]
    assert "cached" in cached["notes"]
    monkeypatch.setattr(memory_cache, "utc_now", lambda: utc_now() + timedelta(hours=2))
    revalidated = run()
    assert depsdev_requests == [None, '"fixture"']
    assert original["retrieved_at"] == revalidated["retrieved_at"]
    assert "revalidated" in revalidated["notes"]
    run("--no-cache")
    assert depsdev_requests == [None, '"fixture"', None]
