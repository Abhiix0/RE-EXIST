"""Unit tests for AFTERLIFE GitHub community demand analysis."""

import pytest

from reexist.afterlife.demand import DemandSignalKind, analyze_community_demand
from reexist.intelligence.github import GitHubIssue, GitHubPullRequest


@pytest.mark.unit
def test_analyze_community_demand_filters_bots_and_classifies_signals() -> None:
    """Bot issues are ignored; compatibility, continued usage, and declining signals are tagged."""
    issues = [
        GitHubIssue.model_validate(
            {
                "id": 1,
                "number": 10,
                "title": "Bump pytest from 7 to 8",
                "state": "open",
                "html_url": "https://github.com/org/repo/issues/10",
                "user": {"id": 100, "login": "dependabot[bot]"},
                "created_at": "2025-01-01T00:00:00Z",
                "updated_at": "2025-01-02T00:00:00Z",
            }
        ),
        GitHubIssue.model_validate(
            {
                "id": 2,
                "number": 11,
                "title": "Python 3.13 compatibility broken on import",
                "state": "open",
                "html_url": "https://github.com/org/repo/issues/11",
                "user": {"id": 101, "login": "alice"},
                "created_at": "2025-02-01T00:00:00Z",
                "updated_at": "2025-02-02T00:00:00Z",
            }
        ),
        GitHubIssue.model_validate(
            {
                "id": 3,
                "number": 12,
                "title": "Obsolete, superseded by stdlib tomllib",
                "state": "closed",
                "html_url": "https://github.com/org/repo/issues/12",
                "user": {"id": 102, "login": "bob"},
                "created_at": "2025-03-01T00:00:00Z",
                "updated_at": "2025-03-02T00:00:00Z",
            }
        ),
    ]
    prs = [
        GitHubPullRequest.model_validate(
            {
                "id": 4,
                "number": 13,
                "title": "Still using in production: fix Python 3.12 typing",
                "state": "open",
                "html_url": "https://github.com/org/repo/pull/13",
                "user": {"id": 103, "login": "carol"},
                "created_at": "2025-04-01T00:00:00Z",
                "updated_at": "2025-04-02T00:00:00Z",
            }
        )
    ]

    observations = analyze_community_demand(
        repository="org/repo",
        investigation_id="inv-dem-01",
        issues=issues,
        pull_requests=prs,
    )
    assert len(observations) == 3
    kinds = {obs.kind for obs in observations}
    assert DemandSignalKind.COMPATIBILITY_REQUEST in kinds
    assert DemandSignalKind.DECLINING_RELEVANCE in kinds
