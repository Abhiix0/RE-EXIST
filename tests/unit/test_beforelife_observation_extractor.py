"""Unit tests for deterministic ProblemObservation extraction."""

from __future__ import annotations

import pytest
from pydantic import AnyHttpUrl

from reexist.beforelife.discovery import (
    DiscoveryCandidate,
    DiscoveryStrategyKind,
    ObservationExtractor,
)
from reexist.models import ClaimEpistemicStatus, ProblemSeverity, SourceType


@pytest.mark.unit
def test_observation_extractor_captures_workarounds_consequences_and_uncertainties() -> None:
    """ObservationExtractor extracts workarounds, consequences, and missing-data flags."""
    cand = DiscoveryCandidate(
        strategy=DiscoveryStrategyKind.GITHUB_ISSUE,
        title="Lockfile verification fails in CI pipelines",
        raw_text=(
            "Our CI pipeline fails whenever Python minor versions drift. "
            "As a workaround we currently have to maintain a custom bash script."
        ),
        source_url=AnyHttpUrl("https://github.com/org/tool/issues/99"),
        source_type=SourceType.GITHUB_ISSUE,
        community_or_repo="org/tool",
        published_at=None,
    )
    obs = ObservationExtractor().extract_one(cand, investigation_id="inv-test-1")

    assert obs.is_model_interpretation is False
    assert obs.source_evidence.epistemic_status == ClaimEpistemicStatus.VERIFIED_OBSERVATION
    assert obs.severity == ProblemSeverity.MEDIUM
    assert obs.affected_workflow == "CI/CD pipeline execution"
    assert any("bash script" in w for w in obs.existing_workarounds)
    assert any("fails" in c for c in obs.reported_consequences)
    assert any("Publication timestamp unavailable" in u for u in obs.uncertainties)
