"""Unit tests for AFTERLIFE bounded search strategy builder."""

from datetime import date

import pytest

from reexist.afterlife.discovery import (
    DiscoveryRequest,
    RepositoryFilter,
    SearchStrategyKind,
    build_search_strategies,
    sanitize_search_term,
)


@pytest.mark.unit
def test_sanitize_search_term_strips_qualifiers_and_control_chars() -> None:
    """User input is sanitized to prevent arbitrary GitHub search qualifier injection."""
    cleaned = sanitize_search_term('cli "tool" org:evil user:admin\n\tdevtools')
    assert "org:" not in cleaned
    assert "user:" not in cleaned
    assert "\n" not in cleaned
    assert cleaned == "cli tool evil admin devtools"


@pytest.mark.unit
def test_build_search_strategies_includes_filters_and_activity_window() -> None:
    """Strategy builder constructs domain and topic queries with configured filters."""
    req = DiscoveryRequest(
        investigation_id="inv-001",
        objective="Find dormant Python CLI tools",
        domain="cli-tools",
        filters=RepositoryFilter(
            languages=["Python"],
            min_stars=10,
            max_stars=500,
            pushed_after=date(2020, 1, 1),
            pushed_before=date(2024, 1, 1),
            allow_archived=False,
            allow_forks=False,
        ),
    )
    strategies = build_search_strategies(req)
    assert len(strategies) == 2
    assert strategies[0].kind == SearchStrategyKind.DOMAIN_KEYWORDS
    assert "language:Python" in strategies[0].query
    assert "stars:10..500" in strategies[0].query
    assert "pushed:2020-01-01..2024-01-01" in strategies[0].query
    assert "archived:false" in strategies[0].query
    assert "fork:false" in strategies[0].query
    assert strategies[1].kind == SearchStrategyKind.TOPIC_TAGGED
    assert "topic:cli-tools" in strategies[1].query


@pytest.mark.unit
def test_build_search_strategies_skips_search_for_explicit_repos_only() -> None:
    """Explicit repository targets without a domain do not trigger broad search queries."""
    req = DiscoveryRequest(
        investigation_id="inv-002",
        objective="Inspect specific repo",
        target_repositories=["org/repo"],
    )
    assert build_search_strategies(req) == []
