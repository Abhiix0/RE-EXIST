"""Unit tests for BEFORELIFE problem discovery contracts."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from pydantic import AnyHttpUrl

from reexist.beforelife.discovery import (
    DiscoveryCandidate,
    DiscoveryStrategyKind,
    ProblemObservation,
)
from reexist.models import ClaimEpistemicStatus, EvidenceRecord, EvidenceReliability, SourceType


@pytest.mark.unit
def test_discovery_candidate_and_observation_adapt_to_shared_models() -> None:
    """DiscoveryCandidate and ProblemObservation adapt cleanly to shared contracts."""
    cand = DiscoveryCandidate(
        strategy=DiscoveryStrategyKind.GITHUB_ISSUE,
        title="Cross-platform lockfile verification missing",
        raw_text="We have to run custom bash scripts to verify Python versions.",
        source_url=AnyHttpUrl("https://github.com/org/repo/issues/5"),
        source_type=SourceType.GITHUB_ISSUE,
        community_or_repo="org/repo",
        published_at=datetime(2026, 11, 10, 12, 0, tzinfo=UTC),
        engagement_score=14,
        comment_count=3,
    )
    meta = cand.to_source_metadata()
    assert meta.community_or_repo == "org/repo"

    ev = EvidenceRecord(
        evidence_id="ev-disc-1",
        investigation_id="inv-1",
        source_url=cand.source_url,
        source_type=cand.source_type,
        claim="Users report custom bash scripts needed for Python version parity.",
        extract=cand.raw_text,
        epistemic_status=ClaimEpistemicStatus.VERIFIED_OBSERVATION,
        reliability=EvidenceReliability.HIGH,
        metadata=meta,
    )
    obs = ProblemObservation(
        strategy=cand.strategy,
        title=cand.title,
        problem_description="Cross-platform Python version parity requires manual scripts.",
        affected_workflow="Local contributor onboarding",
        relevant_users="Python maintainers",
        source_evidence=ev,
        existing_workarounds=["Custom bash scripts"],
        published_at=cand.published_at,
    )
    stmt = obs.to_problem_statement()
    assert stmt.reported_workaround == "Custom bash scripts"
    assert stmt.evidence_refs[0].evidence_id == "ev-disc-1"
