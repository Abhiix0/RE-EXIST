"""Validation tests for BEFORELIFE deduplication and explainable clustering."""

from __future__ import annotations

import pytest
from pydantic import AnyHttpUrl

from reexist.beforelife.clustering import ObservationDeduplicator, ProblemClusterer
from reexist.beforelife.discovery import (
    DiscoveryCandidate,
    DiscoveryStrategyKind,
    ObservationExtractor,
)
from reexist.models import SourceType


def _obs(
    title: str,
    text: str,
    url: str,
    *,
    source_type: SourceType = SourceType.GITHUB_ISSUE,
    community: str | None = "org/repo",
    author: str | None = None,
):
    cand = DiscoveryCandidate(
        strategy=DiscoveryStrategyKind.GITHUB_ISSUE,
        title=title,
        raw_text=text,
        source_url=AnyHttpUrl(url),
        source_type=source_type,
        community_or_repo=community,
        author_handle=author,
    )
    return ObservationExtractor().extract_one(cand, investigation_id="inv-cluster")


@pytest.mark.unit
def test_deduplication_catches_tracking_urls_and_syndicated_copies() -> None:
    """Tracking params and identical syndicated text are deduplicated."""
    obs1 = _obs(
        "Lockfile verification fails on Windows CI",
        "Contributors hit Python version mismatch when running lockfile checks in CI.",
        "https://example.com/post?utm_source=hn",
    )
    obs2 = _obs(
        "Lockfile verification fails on Windows CI",
        "Contributors hit Python version mismatch when running lockfile checks in CI.",
        "https://example.com/post?ref=newsletter",
    )
    obs3 = _obs(
        "Lockfile verification fails on Windows CI",
        "Contributors hit Python version mismatch when running lockfile checks in CI.",
        "https://mirror.example.org/repost",
        source_type=SourceType.WEB_PAGE,
    )
    dedup = ObservationDeduplicator().deduplicate([obs1, obs2, obs3])
    assert len(dedup.unique_observations) == 1
    assert dedup.duplicate_count == 2


@pytest.mark.unit
def test_clustering_groups_related_reports_and_separates_unrelated_keywords() -> None:
    """Related lockfile reports cluster together; unrelated Python reports stay separate."""
    rel1 = _obs(
        "Lockfile verification fails in Windows CI",
        "Maintainers need deterministic lockfile parity checks across workstations.",
        "https://github.com/org/a/issues/1",
        community="org/a",
        author="alice",
    )
    rel2 = _obs(
        "Deterministic lockfile parity check broken on macOS",
        "Lockfile verification fails for contributors across workstations.",
        "https://news.ycombinator.com/item?id=555",
        source_type=SourceType.FORUM,
        community="Hacker News",
        author="bob",
    )
    unrelated = _obs(
        "Async SQLite connection pool deadlock under high concurrency",
        "Database transactions deadlock when asyncio tasks share one connection.",
        "https://github.com/org/db/issues/9",
        community="org/db",
        author="charlie",
    )

    clusters = ProblemClusterer().cluster([rel1, rel2, unrelated])
    assert len(clusters) == 2
    top = clusters[0]
    assert top.cluster.independent_source_count == 2
    assert len(top.cluster.member_problem_ids) == 2
    assert len(clusters[1].cluster.member_problem_ids) == 1


@pytest.mark.unit
def test_clustering_does_not_inflate_same_author_reports() -> None:
    """Multiple distinct reports by the same author in one repo count as 1 origin."""
    o1 = _obs(
        "GraphQL schema diff misses nested enum renames",
        "Schema diff generator fails on nested enum variants during migration.",
        "https://github.com/org/gql/issues/1",
        community="org/gql",
        author="same_dev",
    )
    o2 = _obs(
        "Nested enum variants break schema diff migration",
        "Schema diff generator fails when nested enum variants are renamed.",
        "https://github.com/org/gql/issues/2",
        community="org/gql",
        author="same_dev",
    )
    clusters = ProblemClusterer().cluster([o1, o2])
    assert len(clusters) == 1
    assert clusters[0].cluster.independent_source_count == 1
    assert any("share an origin or author" in u for u in clusters[0].uncertainties)
