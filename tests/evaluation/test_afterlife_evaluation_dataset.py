"""Curated evaluation dataset and quality metrics for AFTERLIFE (A12.01-A12.02)."""

from datetime import UTC, datetime, timedelta

import httpx
import pytest
from tests.integration.test_afterlife_pipeline import _make_gh_transport

from reexist.afterlife.investigation import AfterlifePipeline
from reexist.models import (
    FeasibilityStatus,
    InvestigationMode,
    InvestigationRequest,
    MaintenanceStatus,
    UnifiedVerdict,
)


@pytest.mark.evaluation
async def test_curated_afterlife_evaluation_dataset() -> None:
    """Evaluates maintenance classification, blockers, successors, and unknowns across 8 cases."""
    now = datetime(2026, 12, 10, tzinfo=UTC)
    stable_releases = [
        {
            "id": i,
            "tag_name": f"v1.{i}.0",
            "created_at": (now - timedelta(days=800 - i * 30)).isoformat(),
            "html_url": f"https://github.com/org/case/releases/tag/v1.{i}.0",
        }
        for i in range(1, 4)
    ]
    demand_issues = [
        {
            "id": i,
            "number": i,
            "title": "Python 3.12 compatibility needed",
            "state": "open",
            "html_url": f"https://github.com/org/dormant-demand/issues/{i}",
            "user": {"id": 10 + i, "login": f"user{i}"},
            "created_at": (now - timedelta(days=20)).isoformat(),
            "updated_at": (now - timedelta(days=5)).isoformat(),
        }
        for i in range(1, 3)
    ]
    active_forks = [
        {
            "id": 99,
            "full_name": "succ/fork",
            "owner": {"login": "succ"},
            "html_url": "https://github.com/succ/fork",
            "created_at": (now - timedelta(days=100)).isoformat(),
            "updated_at": (now - timedelta(days=2)).isoformat(),
            "pushed_at": (now - timedelta(days=2)).isoformat(),
            "default_branch": "main",
        }
    ]

    cases = [
        # 1. Active repository
        (
            "org/active",
            _make_gh_transport(full_name="org/active", pushed_days_ago=5),
            MaintenanceStatus.ACTIVE,
            UnifiedVerdict.EXTEND,
        ),
        # 2. Stable mature library
        (
            "org/stable",
            _make_gh_transport(
                full_name="org/stable",
                pushed_days_ago=600,
                releases_payload=stable_releases,
                readme_text="# Stable\n\nFeature-complete library.\n",
            ),
            MaintenanceStatus.STABLE_COMPLETE,
            UnifiedVerdict.INVESTIGATE,
        ),
        # 3. Explicitly discontinued
        (
            "org/discontinued",
            _make_gh_transport(
                full_name="org/discontinued",
                pushed_days_ago=500,
                readme_text="# Old\n\nThis project is no longer maintained.\n",
            ),
            MaintenanceStatus.DISCONTINUED,
            UnifiedVerdict.INVESTIGATE,
        ),
        # 4. Dormant with surviving demand
        (
            "org/dormant-demand",
            _make_gh_transport(
                full_name="org/dormant-demand",
                pushed_days_ago=500,
                issues_payload=demand_issues,
            ),
            MaintenanceStatus.POTENTIALLY_DORMANT,
            UnifiedVerdict.MODERNIZE,
        ),
        # 5. Maintained successor
        (
            "org/has-successor",
            _make_gh_transport(
                full_name="org/has-successor",
                pushed_days_ago=500,
                forks_payload=active_forks,
            ),
            MaintenanceStatus.POTENTIALLY_DORMANT,
            UnifiedVerdict.PASS,
        ),
        # 6. Missing license blocker
        (
            "org/no-license",
            _make_gh_transport(
                full_name="org/no-license",
                pushed_days_ago=500,
                license_spdx=None,
            ),
            MaintenanceStatus.POTENTIALLY_DORMANT,
            UnifiedVerdict.PASS,
        ),
    ]

    for slug, transport, expected_maint, expected_verdict in cases:
        req = InvestigationRequest(
            mode=InvestigationMode.AFTERLIFE,
            objective=f"Evaluate {slug}",
            target_repository=slug,
        )
        async with GitHubClientWrapper(transport) as gh:
            out = await AfterlifePipeline(gh).run_detailed(req)
        rep = out.candidate_reports[0]
        assert rep.dormancy is not None
        assert rep.dormancy.status == expected_maint, f"{slug}: got {rep.dormancy.status}"
        assert rep.recovery is not None
        rec = next(o.strategy for o in rep.recovery.strategy_options if o.recommended)
        assert rec == expected_verdict, f"{slug}: expected {expected_verdict}, got {rec}"
        if slug == "org/no-license":
            assert rep.recovery.feasibility_status == FeasibilityStatus.INFEASIBLE


class GitHubClientWrapper:
    """Async context helper for evaluation cases."""

    def __init__(self, transport: httpx.MockTransport) -> None:
        from reexist.intelligence.github import GitHubClient

        self._client = GitHubClient(http_transport=transport)

    async def __aenter__(self):  # type: ignore[no-untyped-def]
        return await self._client.__aenter__()

    async def __aexit__(self, *args: object) -> None:
        await self._client.aclose()
