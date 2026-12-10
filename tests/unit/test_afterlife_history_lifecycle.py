"""Unit tests for AFTERLIFE project purpose and lifecycle evidence extraction."""

import pytest

from reexist.afterlife.history import LifecycleStatementKind, extract_project_lifecycle
from reexist.intelligence.github import GitHubFileContent, GitHubRepository
from reexist.models import ClaimEpistemicStatus


@pytest.mark.unit
def test_extract_project_lifecycle_preserves_direct_quotes_and_unknown_cause() -> None:
    """Extracts stated purpose and discontinuation quotes without inventing abandonment causes."""
    repo = GitHubRepository.model_validate(
        {
            "id": 1,
            "name": "tool",
            "full_name": "org/tool",
            "owner": {"login": "org"},
            "description": "Local SQLite schema diff utility.",
            "html_url": "https://github.com/org/tool",
            "default_branch": "main",
            "created_at": "2020-01-01T00:00:00Z",
            "updated_at": "2024-01-01T00:00:00Z",
        }
    )
    readme = GitHubFileContent(
        name="README.md",
        path="README.md",
        sha="1234567",
        size=100,
        type="file",
        decoded_text=(
            "# Tool\n\n"
            "This project is no longer maintained. Please see moved to org/tool-v2.\n\n"
            "Helps developers inspect local SQLite schemas safely.\n"
        ),
    )

    summary = extract_project_lifecycle(repo, repository_name="org/tool", readme=readme)
    assert summary.stated_purpose == "Local SQLite schema diff utility."
    assert len(summary.purpose_extracts) == 2
    assert summary.purpose_extracts[0].epistemic_status == ClaimEpistemicStatus.VERIFIED_OBSERVATION
    assert any(
        ext.kind in {LifecycleStatementKind.DISCONTINUATION, LifecycleStatementKind.SUCCESSOR}
        for ext in summary.lifecycle_extracts
    )
    assert summary.abandonment_cause_stated is None
