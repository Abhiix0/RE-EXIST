"""Bounded GitHub search strategy builder for AFTERLIFE discovery."""

from __future__ import annotations

import re

from reexist.afterlife.discovery.models import (
    DiscoveryRequest,
    RepositoryFilter,
    SearchStrategy,
    SearchStrategyKind,
)

_CONTROL_OR_OPERATOR_RE = re.compile(r"[\x00-\x1f\x7f\"`]+")
_WHITESPACE_RE = re.compile(r"\s+")
_QUALIFIER_PREFIX_RE = re.compile(r"\b[a-zA-Z0-9_-]+:")


def sanitize_search_term(text: str) -> str:
    """Sanitize a free-text search term to prevent GitHub qualifier injection."""
    cleaned = _CONTROL_OR_OPERATOR_RE.sub(" ", text)
    cleaned = _QUALIFIER_PREFIX_RE.sub("", cleaned)
    cleaned = _WHITESPACE_RE.sub(" ", cleaned).strip()
    return cleaned


def _format_qualifier_filters(flt: RepositoryFilter) -> list[str]:
    qualifiers: list[str] = []
    for lang in flt.languages[:3]:
        safe_lang = sanitize_search_term(lang)
        if safe_lang:
            qualifiers.append(f"language:{safe_lang}")

    if flt.min_stars is not None and flt.max_stars is not None:
        qualifiers.append(f"stars:{flt.min_stars}..{flt.max_stars}")
    elif flt.min_stars is not None:
        qualifiers.append(f"stars:>={flt.min_stars}")
    elif flt.max_stars is not None:
        qualifiers.append(f"stars:<={flt.max_stars}")

    if flt.pushed_after is not None and flt.pushed_before is not None:
        qualifiers.append(f"pushed:{flt.pushed_after.isoformat()}..{flt.pushed_before.isoformat()}")
    elif flt.pushed_after is not None:
        qualifiers.append(f"pushed:>={flt.pushed_after.isoformat()}")
    elif flt.pushed_before is not None:
        qualifiers.append(f"pushed:<={flt.pushed_before.isoformat()}")

    if flt.allow_archived is False:
        qualifiers.append("archived:false")
    elif flt.allow_archived is True:
        qualifiers.append("archived:true")

    if flt.allow_forks is False:
        qualifiers.append("fork:false")
    elif flt.allow_forks is True:
        qualifiers.append("fork:true")

    return qualifiers


def build_search_strategies(request: DiscoveryRequest) -> list[SearchStrategy]:
    """Construct bounded GitHub search strategies from a DiscoveryRequest."""
    if request.strategies:
        return list(request.strategies)

    # If only explicit repositories are requested without a domain, no search queries are needed.
    if request.target_repositories and not request.domain:
        return []

    qualifiers = _format_qualifier_filters(request.filters)
    raw_topic = request.domain or request.objective
    sanitized_topic = sanitize_search_term(raw_topic)

    strategies: list[SearchStrategy] = []
    if sanitized_topic:
        terms = f'"{sanitized_topic}"' if " " in sanitized_topic else sanitized_topic
        query_parts = [terms, *qualifiers]
        strategies.append(
            SearchStrategy(
                name="domain_keywords",
                kind=SearchStrategyKind.DOMAIN_KEYWORDS,
                query=" ".join(query_parts),
                sort="updated",
                order="desc",
                max_pages=2,
                max_results=min(30, request.max_candidates * 2),
                rationale=(
                    "Discover repositories matching the target domain and filters; "
                    "low activity is treated as a discovery signal, not proof of abandonment."
                ),
            )
        )

        # Add a topic-focused strategy for single/hyphenated domain tokens.
        topic_slug = re.sub(r"[^a-z0-9-]+", "-", sanitized_topic.lower()).strip("-")
        if topic_slug and len(topic_slug) <= 50:
            topic_parts = [f"topic:{topic_slug}", *qualifiers]
            strategies.append(
                SearchStrategy(
                    name="topic_tagged",
                    kind=SearchStrategyKind.TOPIC_TAGGED,
                    query=" ".join(topic_parts),
                    sort="updated",
                    order="desc",
                    max_pages=1,
                    max_results=min(20, request.max_candidates),
                    rationale="Discover repositories explicitly tagged with the domain topic.",
                )
            )

    return strategies
