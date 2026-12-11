"""Unit tests for BEFORELIFE demand validation and contradictory evidence."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from pydantic import AnyHttpUrl

from reexist.beforelife.clustering import ProblemClusterer
from reexist.beforelife.demand import DemandValidator
from reexist.beforelife.discovery import (
    DiscoveryCandidate,
    DiscoveryStrategyKind,
    ObservationExtractor,
)
from reexist.models import ConfidenceLevel, ProblemSeverity, SourceType


def _make_obs(
    title: str,
    text: str,
    url: str,
    *,
    source_type: SourceType,
    community: str,
    author: str,
    published_at: datetime,
):
    cand = DiscoveryCandidate(
        strategy=DiscoveryStrategyKind.GITHUB_ISSUE,
        title=title,
        raw_text=text,
        source_url=AnyHttpUrl(url),
        source_type=source_type,
        community_or_repo=community,
        author_handle=author,
        published_at=published_at,
    )
    return ObservationExtractor().extract_one(cand, investigation_id="inv-demand")


@pytest.mark.unit
def test_demand_validator_scores_multi_source_recent_demand_high() -> None:
    """Three independent recent reports across 2+ source types yield HIGH demand."""
    now = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)
    recent = now - timedelta(days=15)
    obs = [
        _make_obs(
            "Lockfile parity fails in CI",
            "Our CI fails when lockfile parity drifts; workaround is a bash script.",
            "https://github.com/org/a/issues/1",
            source_type=SourceType.GITHUB_ISSUE,
            community="org/a",
            author="u1",
            published_at=recent,
        ),
        _make_obs(
            "Lockfile parity broken across OSes",
            "Contributors hit lockfile parity errors on Windows vs Linux.",
            "https://news.ycombinator.com/item?id=101",
            source_type=SourceType.FORUM,
            community="Hacker News",
            author="u2",
            published_at=recent,
        ),
        _make_obs(
            "Deterministic lockfile parity check needed",
            "How do teams enforce lockfile parity in CI?",
            "https://stackoverflow.com/questions/202",
            source_type=SourceType.FORUM,
            community="stackoverflow",
            author="u3",
            published_at=recent,
        ),
    ]
    groups = ProblemClusterer().cluster(obs)
    demand = DemandValidator().assess(groups[0], reference_time=now)

    assert demand.independent_reports == 3
    assert demand.evidence_diversity_count == 2
    assert demand.is_unresolved is True
    assert demand.demand_signal_strength == ConfidenceLevel.HIGH
    assert demand.severity == ProblemSeverity.MEDIUM
    assert demand.workaround_prevalence is not None


@pytest.mark.unit
def test_demand_validator_downgrades_contradictory_and_stale_evidence() -> None:
    """Resolution cues and stale timestamps downgrade demand and preserve contradictions."""
    now = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)
    stale = now - timedelta(days=400)
    obs = [
        _make_obs(
            "Lockfile parity fails in CI",
            "Our CI fails when lockfile parity drifts.",
            "https://github.com/org/a/issues/1",
            source_type=SourceType.GITHUB_ISSUE,
            community="org/a",
            author="u1",
            published_at=stale,
        ),
        _make_obs(
            "Lockfile parity fixed in v2.1",
            "Lockfile parity is already supported and fixed in v2.1 natively.",
            "https://github.com/org/a/issues/2",
            source_type=SourceType.GITHUB_ISSUE,
            community="org/a",
            author="u2",
            published_at=now - timedelta(days=10),
        ),
    ]
    groups = ProblemClusterer().cluster(obs)
    demand = DemandValidator().assess(groups[0], reference_time=now)

    assert len(demand.contradictory_evidence_refs) == 1
    assert demand.is_unresolved is None
    assert demand.demand_signal_strength == ConfidenceLevel.LOW
