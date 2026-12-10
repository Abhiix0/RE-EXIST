"""Unit tests for GitHub evidence provenance and partial-result preservation."""

import httpx
import pytest

from reexist.intelligence.github import (
    GitHubAuthenticationError,
    GitHubBudgetExhaustedError,
    GitHubClient,
    GitHubConfig,
    GitHubNetworkError,
    GitHubNotFoundError,
    GitHubPermissionError,
    GitHubQueryError,
    GitHubRateLimitError,
    GitHubResponseError,
    GitHubTimeoutError,
    collect_repository_snapshot,
    to_investigation_error,
)
from reexist.models import ErrorSeverity, SourceType


@pytest.mark.unit
@pytest.mark.parametrize(
    ("exc", "expected_code", "expected_severity", "expected_retryable"),
    [
        (GitHubAuthenticationError(), "GITHUB_AUTH_ERROR", ErrorSeverity.FATAL, False),
        (GitHubPermissionError(), "GITHUB_PERMISSION_DENIED", ErrorSeverity.RECOVERABLE, False),
        (GitHubNotFoundError(), "GITHUB_NOT_FOUND", ErrorSeverity.RECOVERABLE, False),
        (
            GitHubRateLimitError(retry_after_seconds=5.0, is_secondary=True),
            "GITHUB_SECONDARY_RATE_LIMIT",
            ErrorSeverity.RECOVERABLE,
            True,
        ),
        (GitHubQueryError(), "GITHUB_INVALID_QUERY", ErrorSeverity.RECOVERABLE, False),
        (
            GitHubBudgetExhaustedError(10),
            "GITHUB_BUDGET_EXHAUSTED",
            ErrorSeverity.RECOVERABLE,
            False,
        ),
        (GitHubNetworkError(), "GITHUB_NETWORK_ERROR", ErrorSeverity.RECOVERABLE, True),
        (GitHubTimeoutError(), "GITHUB_TIMEOUT", ErrorSeverity.RECOVERABLE, True),
        (GitHubResponseError(), "GITHUB_INVALID_RESPONSE", ErrorSeverity.RECOVERABLE, False),
        (
            NotImplementedError("unsupported"),
            "GITHUB_UNSUPPORTED_OPERATION",
            ErrorSeverity.RECOVERABLE,
            False,
        ),
    ],
)
def test_error_mapping_preserves_categories(
    exc: Exception,
    expected_code: str,
    expected_severity: ErrorSeverity,
    expected_retryable: bool,
) -> None:
    """Every GitHub exception maps to a consistent shared InvestigationError."""
    mapped = to_investigation_error(exc, component="intelligence.github")
    assert mapped.code == expected_code
    assert mapped.severity == expected_severity
    assert mapped.retryable is expected_retryable


@pytest.mark.unit
async def test_collect_repository_snapshot_preserves_partial_evidence_on_budget_exhaustion() -> (
    None
):
    """When budget runs out mid-snapshot, collected metadata and evidence are preserved."""

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path == "/repos/org/dormant":
            return httpx.Response(
                200,
                json={
                    "id": 77,
                    "name": "dormant",
                    "full_name": "org/dormant",
                    "owner": {"login": "org"},
                    "html_url": "https://github.com/org/dormant",
                    "default_branch": "main",
                    "created_at": "2021-01-01T00:00:00Z",
                    "updated_at": "2024-01-01T00:00:00Z",
                    "pushed_at": "2023-01-01T00:00:00Z",
                },
            )
        if path == "/repos/org/dormant/commits":
            return httpx.Response(
                200,
                json=[
                    {
                        "sha": "1234567abcdef",
                        "html_url": "https://github.com/org/dormant/commit/1234567abcdef",
                        "commit": {
                            "message": "Last commit",
                            "author": {"name": "Dev", "date": "2023-01-01T00:00:00Z"},
                        },
                    }
                ],
            )
        return httpx.Response(404)

    # Budget allows metadata + commits (2 requests), then exhausts on releases/issues/etc.
    config = GitHubConfig(request_budget=2)
    async with GitHubClient(config, http_transport=httpx.MockTransport(handler)) as client:
        snapshot = await collect_repository_snapshot(
            client,
            "org/dormant",
            investigation_id="inv-test-001",
        )

    assert snapshot.repository is not None
    assert snapshot.repository.full_name == "org/dormant"
    assert len(snapshot.commits) == 1
    assert snapshot.partial_info.is_partial is True
    assert snapshot.partial_info.budget_exhausted is True
    assert "repository_metadata" in snapshot.partial_info.completed_stages
    assert "commit_history" in snapshot.partial_info.completed_stages
    assert "license" in snapshot.partial_info.incomplete_stages
    assert len(snapshot.evidence) == 2
    assert snapshot.evidence[0].source_type == SourceType.GITHUB_REPO
    assert snapshot.evidence[0].retrieved_at.tzinfo is not None
    assert any(err.code == "GITHUB_BUDGET_EXHAUSTED" for err in snapshot.errors)
    assert snapshot.unknowns
