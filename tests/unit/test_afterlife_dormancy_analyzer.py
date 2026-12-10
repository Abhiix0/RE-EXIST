"""Unit tests for AFTERLIFE deterministic maintenance activity analysis."""

from datetime import UTC, datetime, timedelta

import pytest

from reexist.afterlife.dormancy import (
    ExplicitLifecycleSignal,
    extract_maintenance_signals,
    is_automated_commit,
)
from reexist.intelligence.github import GitHubCommit, GitHubRepository


@pytest.mark.unit
def test_is_automated_commit_identifies_bots_and_dep_bumps() -> None:
    """Automated dependency bot commits are separated from human maintainer commits."""
    bot_commit = GitHubCommit(
        sha="1111111",
        message="chore(deps): bump httpx from 0.27 to 0.28",
        author_login="dependabot[bot]",
    )
    human_commit = GitHubCommit(
        sha="2222222",
        message="fix: resolve edge case in parser",
        author_login="maintainer",
    )
    assert is_automated_commit(bot_commit) is True
    assert is_automated_commit(human_commit) is False


@pytest.mark.unit
def test_extract_signals_ignores_updated_at_and_detects_explicit_discontinuation() -> None:
    """Metadata updated_at does not count as commit activity; README statements are captured."""
    now = datetime(2026, 12, 10, tzinfo=UTC)
    repo = GitHubRepository.model_validate(
        {
            "id": 1,
            "name": "old-lib",
            "full_name": "org/old-lib",
            "owner": {"login": "org"},
            "html_url": "https://github.com/org/old-lib",
            "default_branch": "main",
            "created_at": "2018-01-01T00:00:00Z",
            "updated_at": (now - timedelta(days=1)).isoformat(),
            "pushed_at": (now - timedelta(days=600)).isoformat(),
        }
    )
    bot_commit = GitHubCommit(
        sha="3333333",
        message="chore(deps): bump pytest",
        author_login="renovate[bot]",
        authored_at=now - timedelta(days=10),
    )

    signals = extract_maintenance_signals(
        repo,
        repository_name="org/old-lib",
        commits=[bot_commit],
        readme_text="This project is no longer maintained. Moved to org/new-lib.",
        observed_at=now,
    )

    assert signals.days_since_last_push == 600
    assert signals.automated_commits_365d == 1
    assert signals.meaningful_commits_365d == 0
    assert signals.explicit_signal == ExplicitLifecycleSignal.MOVED_TO_SUCCESSOR
    assert signals.successor_reference == "org/new-lib"
    assert "releases" in signals.missing_signals
