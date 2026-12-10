"""Unit tests for typed GitHub intelligence models."""

from datetime import UTC

import pytest
from pydantic import ValidationError

from reexist.intelligence.github import (
    GitHubCommit,
    GitHubFork,
    GitHubIssue,
    GitHubRepository,
    GitHubTree,
    parse_repo_slug,
)


@pytest.mark.unit
def test_repository_model_parses_github_payload_and_ignores_extra_fields() -> None:
    """GitHubRepository extracts nested owner login, preserves nullables, and ignores extras."""
    payload = {
        "id": 101,
        "name": "dormant-cli",
        "full_name": "example-org/dormant-cli",
        "owner": {"login": "example-org", "id": 1},
        "description": None,
        "html_url": "https://github.com/example-org/dormant-cli",
        "language": "Python",
        "topics": ["cli", "devtools"],
        "default_branch": "main",
        "created_at": "2022-01-01T00:00:00Z",
        "updated_at": "2024-05-01T12:00:00Z",
        "pushed_at": None,
        "stargazers_count": 42,
        "forks_count": 5,
        "open_issues_count": 3,
        "archived": False,
        "disabled": False,
        "fork": False,
        "visibility": "public",
        "license": {"key": "mit", "name": "MIT License", "spdx_id": "MIT", "url": None},
        "unknown_future_github_field": {"nested": True},
    }

    repo = GitHubRepository.model_validate(payload)
    assert repo.owner == "example-org"
    assert repo.description is None
    assert repo.pushed_at is None
    assert repo.created_at.tzinfo == UTC
    assert repo.license is not None
    assert repo.license.spdx_id == "MIT"

    round_trip = GitHubRepository.model_validate_json(repo.model_dump_json())
    assert round_trip == repo


@pytest.mark.unit
def test_commit_and_fork_models_handle_missing_optional_fields() -> None:
    """GitHubCommit and GitHubFork preserve missing author/timestamp fields."""
    commit = GitHubCommit.model_validate(
        {
            "sha": "abcdef1234567",
            "html_url": "https://github.com/example-org/repo/commit/abcdef1234567",
            "commit": {
                "message": "Initial commit",
                "author": {"name": "Dev", "email": None, "date": "2023-06-01T10:00:00Z"},
                "committer": None,
            },
            "author": None,
        }
    )
    assert commit.author_login is None
    assert commit.author_name == "Dev"
    assert commit.committed_at is None

    fork = GitHubFork.model_validate(
        {
            "id": 202,
            "full_name": "other/dormant-cli",
            "owner": {"login": "other"},
            "html_url": "https://github.com/other/dormant-cli",
            "created_at": "2024-01-01T00:00:00Z",
            "updated_at": "2024-01-02T00:00:00Z",
            "pushed_at": None,
            "default_branch": "main",
        }
    )
    assert fork.owner_login == "other"
    assert fork.pushed_at is None


@pytest.mark.unit
def test_issue_detects_pull_request_marker_and_normalizes_labels() -> None:
    """GitHubIssue marks items containing pull_request metadata and flattens labels."""
    issue = GitHubIssue.model_validate(
        {
            "id": 1,
            "number": 12,
            "title": "Fix Python 3.12",
            "state": "open",
            "html_url": "https://github.com/example-org/repo/pull/12",
            "labels": [{"name": "bug"}, {"name": "python3.12"}],
            "comments": 2,
            "created_at": "2025-01-01T00:00:00Z",
            "updated_at": "2025-01-02T00:00:00Z",
            "pull_request": {"url": "https://api.github.com/repos/example-org/repo/pulls/12"},
        }
    )
    assert issue.is_pull_request is True
    assert issue.labels == ["bug", "python3.12"]


@pytest.mark.unit
def test_tree_and_required_field_validation() -> None:
    """GitHubTree preserves truncated flag; missing required fields are rejected."""
    tree = GitHubTree.model_validate(
        {
            "sha": "1234567abcdef",
            "truncated": True,
            "tree": [
                {
                    "path": "README.md",
                    "mode": "100644",
                    "type": "blob",
                    "sha": "abcdef1",
                    "size": 10,
                }
            ],
        }
    )
    assert tree.truncated is True
    assert len(tree.entries) == 1

    with pytest.raises(ValidationError):
        GitHubRepository.model_validate({"id": 1, "name": "missing-required"})


@pytest.mark.unit
@pytest.mark.parametrize("bad_slug", ["", "onlyowner", "a/b/c", "../repo", "owner/bad space"])
def test_parse_repo_slug_rejects_invalid_identifiers(bad_slug: str) -> None:
    """Invalid owner/repo identifiers are rejected."""
    with pytest.raises(ValueError):
        parse_repo_slug(bad_slug)
