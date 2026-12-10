"""Deterministic evaluation suite for AFTERLIFE dormancy classification scenarios."""

from datetime import UTC, datetime, timedelta

import pytest

from reexist.afterlife.dormancy import (
    DormancyThresholds,
    MaintenanceSignals,
    classify_dormancy,
    extract_maintenance_signals,
)
from reexist.intelligence.github import GitHubCommit, GitHubIssue, GitHubRelease, GitHubRepository
from reexist.models import ConfidenceLevel, MaintenanceStatus


def _base_repo(
    full_name: str,
    *,
    archived: bool = False,
    pushed_days_ago: int = 10,
    updated_days_ago: int = 10,
    open_issues_count: int = 2,
    description: str | None = None,
    now: datetime,
) -> GitHubRepository:
    owner, name = full_name.split("/")
    return GitHubRepository.model_validate(
        {
            "id": 1,
            "name": name,
            "full_name": full_name,
            "owner": {"login": owner},
            "description": description,
            "html_url": f"https://github.com/{full_name}",
            "default_branch": "main",
            "created_at": (now - timedelta(days=1500)).isoformat(),
            "updated_at": (now - timedelta(days=updated_days_ago)).isoformat(),
            "pushed_at": (now - timedelta(days=pushed_days_ago)).isoformat(),
            "open_issues_count": open_issues_count,
            "archived": archived,
        }
    )


@pytest.mark.evaluation
def test_false_abandonment_prevented_when_maintainer_answers_issues() -> None:
    """Old commit history with active maintainer issue support is LOW_ACTIVITY, not dormant."""
    now = datetime(2026, 12, 10, tzinfo=UTC)
    repo = _base_repo("org/stable-supported", pushed_days_ago=600, now=now)
    old_commit = GitHubCommit(
        sha="1111111",
        message="release 1.0",
        author_login="org",
        authored_at=now - timedelta(days=600),
    )
    maintainer_issue = GitHubIssue(
        id=1,
        number=5,
        title="Release notes",
        state="open",
        html_url="https://github.com/org/stable-supported/issues/5",
        user={"id": 1, "login": "org"},
        created_at=now - timedelta(days=20),
        updated_at=now - timedelta(days=10),
    )
    signals = extract_maintenance_signals(
        repo,
        repository_name="org/stable-supported",
        commits=[old_commit],
        releases=[],
        issues=[maintainer_issue],
        pull_requests=[],
        readme_text="Utility library.",
        observed_at=now,
    )
    assessment = classify_dormancy(signals)
    assert assessment.status == MaintenanceStatus.LOW_ACTIVITY
    assert assessment.contradictions


@pytest.mark.evaluation
def test_false_activity_detected_on_bot_only_commits_and_metadata_updates() -> None:
    """Recent updated_at and bot commits do not make an unmaintained repo ACTIVE."""
    now = datetime(2026, 12, 10, tzinfo=UTC)
    repo = _base_repo(
        "org/bot-active",
        pushed_days_ago=5,
        updated_days_ago=1,
        open_issues_count=20,
        now=now,
    )
    bot_commit = GitHubCommit(
        sha="2222222",
        message="chore(deps): bump foo",
        author_login="dependabot[bot]",
        authored_at=now - timedelta(days=5),
    )
    signals = extract_maintenance_signals(
        repo,
        repository_name="org/bot-active",
        commits=[bot_commit],
        releases=[],
        issues=[],
        pull_requests=[],
        readme_text="CLI tool.",
        observed_at=now,
    )
    assessment = classify_dormancy(signals)
    assert assessment.status != MaintenanceStatus.ACTIVE
    assert any("automated/bot-authored" in c for c in assessment.contradictions)


@pytest.mark.evaluation
def test_stable_complete_project_not_misclassified_as_dormant() -> None:
    """Mature multi-release library with low issue pressure is STABLE_COMPLETE."""
    now = datetime(2026, 12, 10, tzinfo=UTC)
    repo = _base_repo("org/mature-lib", pushed_days_ago=700, open_issues_count=1, now=now)
    releases = [
        GitHubRelease(
            id=i,
            tag_name=f"v1.{i}.0",
            created_at=now - timedelta(days=800 - i * 50),
            html_url=f"https://github.com/org/mature-lib/releases/tag/v1.{i}.0",
        )
        for i in range(1, 4)
    ]
    signals = extract_maintenance_signals(
        repo,
        repository_name="org/mature-lib",
        commits=[],
        releases=releases,
        issues=[],
        pull_requests=[],
        readme_text="Feature-complete parser.",
        observed_at=now,
    )
    assessment = classify_dormancy(signals)
    assert assessment.status == MaintenanceStatus.STABLE_COMPLETE


@pytest.mark.evaluation
def test_archived_with_successor_and_missing_evidence_and_boundaries() -> None:
    """Validates archived+successor, missing evidence -> UNKNOWN, and exact day boundaries."""
    now = datetime(2026, 12, 10, tzinfo=UTC)
    archived_repo = _base_repo("org/archived-lib", archived=True, pushed_days_ago=400, now=now)
    arch_signals = extract_maintenance_signals(
        archived_repo,
        repository_name="org/archived-lib",
        readme_text="Archived. Moved to https://github.com/org/new-lib.",
        observed_at=now,
    )
    arch_assessment = classify_dormancy(arch_signals)
    assert arch_assessment.status == MaintenanceStatus.ARCHIVED
    assert arch_assessment.signals.successor_reference == "https://github.com/org/new-lib"

    missing_signals = extract_maintenance_signals(
        None,
        repository_name="org/inaccessible",
        observed_at=now,
    )
    missing_assessment = classify_dormancy(missing_signals)
    assert missing_assessment.status == MaintenanceStatus.UNKNOWN
    assert missing_assessment.confidence == ConfidenceLevel.INSUFFICIENT

    thresholds = DormancyThresholds(active_commit_days=90, low_activity_commit_days=365)
    boundary_active = classify_dormancy(
        MaintenanceSignals(
            repository="org/boundary",
            days_since_last_commit=90,
            meaningful_commits_365d=1,
        ),
        thresholds=thresholds,
    )
    assert boundary_active.status == MaintenanceStatus.ACTIVE

    boundary_low = classify_dormancy(
        MaintenanceSignals(
            repository="org/boundary",
            days_since_last_commit=91,
            meaningful_commits_365d=1,
        ),
        thresholds=thresholds,
    )
    assert boundary_low.status == MaintenanceStatus.LOW_ACTIVITY
