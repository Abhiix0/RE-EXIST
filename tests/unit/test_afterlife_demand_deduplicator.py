"""Unit tests for AFTERLIFE demand deduplication and evidence quality."""

from datetime import UTC, datetime, timedelta

import pytest
from pydantic import AnyUrl

from reexist.afterlife.demand import (
    DemandObservation,
    DemandSignalKind,
    deduplicate_demand_observations,
)
from reexist.models import EvidenceReliability


@pytest.mark.unit
def test_deduplicate_marks_repeat_authors_non_independent_and_downgrades_stale() -> None:
    """Deduplicate URLs/text, mark repeat authors non-independent, and downgrade stale items."""
    now = datetime(2026, 12, 10, tzinfo=UTC)
    obs_list = [
        DemandObservation(
            observation_id="1",
            kind=DemandSignalKind.COMPATIBILITY_REQUEST,
            summary="Need Python 3.12 support",
            source_url=AnyUrl("https://github.com/org/repo/issues/1"),
            author_login="alice",
            observed_at=now - timedelta(days=10),
            reliability=EvidenceReliability.HIGH,
        ),
        DemandObservation(
            observation_id="1-dup",
            kind=DemandSignalKind.COMPATIBILITY_REQUEST,
            summary="Need Python 3.12 support",
            source_url=AnyUrl("https://github.com/org/repo/issues/1"),
            author_login="alice",
            observed_at=now - timedelta(days=10),
        ),
        DemandObservation(
            observation_id="2",
            kind=DemandSignalKind.COMPATIBILITY_REQUEST,
            summary="Also fails on Python 3.13",
            source_url=AnyUrl("https://github.com/org/repo/issues/2"),
            author_login="alice",
            observed_at=now - timedelta(days=900),
            reliability=EvidenceReliability.MODERATE,
        ),
    ]

    deduped = deduplicate_demand_observations(obs_list, reference_time=now, stale_days=730)
    assert len(deduped) == 2
    assert deduped[0].is_independent is True
    assert deduped[0].reliability == EvidenceReliability.HIGH
    assert deduped[1].is_independent is False
    assert deduped[1].reliability == EvidenceReliability.LOW
