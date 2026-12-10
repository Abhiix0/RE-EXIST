"""Unit tests for AFTERLIFE repository discovery contracts."""

from datetime import date

import pytest
from pydantic import ValidationError

from reexist.afterlife.discovery import (
    DiscoveryRequest,
    FilterEvaluation,
    FilterOutcome,
    RepositoryFilter,
)


@pytest.mark.unit
def test_repository_filter_validates_ranges_and_distinguishes_unknown() -> None:
    """RepositoryFilter validates bounds and FilterOutcome separates UNKNOWN from FAILED."""
    flt = RepositoryFilter(
        languages=["Python"],
        min_stars=5,
        max_stars=500,
        pushed_after=date(2020, 1, 1),
        pushed_before=date(2024, 1, 1),
    )
    assert flt.languages == ["Python"]

    unknown_eval = FilterEvaluation(
        filter_name="license",
        outcome=FilterOutcome.UNKNOWN,
        reason="Repository license metadata is missing.",
    )
    failed_eval = FilterEvaluation(
        filter_name="license",
        outcome=FilterOutcome.FAILED,
        reason="Repository license is not in allowed SPDX list.",
    )
    assert unknown_eval.outcome != failed_eval.outcome

    with pytest.raises(ValidationError):
        RepositoryFilter(min_stars=100, max_stars=10)

    with pytest.raises(ValidationError):
        RepositoryFilter(pushed_after=date(2025, 1, 1), pushed_before=date(2024, 1, 1))


@pytest.mark.unit
def test_discovery_request_validates_target_repository_slugs() -> None:
    """DiscoveryRequest validates owner/repo targets and rejects malformed slugs."""
    req = DiscoveryRequest(
        investigation_id="inv-001",
        objective="Discover dormant Python CLI tools.",
        target_repositories=["example-org/dormant-cli"],
    )
    assert req.target_repositories == ["example-org/dormant-cli"]

    with pytest.raises(ValidationError):
        DiscoveryRequest(
            investigation_id="inv-001",
            objective="Invalid slug test",
            target_repositories=["not-a-valid-slug"],
        )
