"""Deterministic deduplication of repeated, copied, and syndicated problem evidence."""

from __future__ import annotations

import hashlib
import re
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from pydantic import Field

from reexist.beforelife.discovery.models import ProblemObservation
from reexist.models import ReexistBaseModel

_TRACKING_PARAMS = frozenset(
    {"utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content", "ref"}
)
_TOKEN_RE = re.compile(r"[a-z0-9]+")


def canonicalize_url(url: str) -> str:
    """Normalize URL by lowercasing scheme/host, removing fragments and tracking params."""
    parsed = urlparse(url.strip())
    query_pairs = [
        (k, v)
        for k, v in parse_qsl(parsed.query, keep_blank_values=False)
        if k.lower() not in _TRACKING_PARAMS
    ]
    path = parsed.path.rstrip("/") or "/"
    return urlunparse(
        (
            parsed.scheme.lower(),
            parsed.netloc.lower(),
            path,
            "",
            urlencode(sorted(query_pairs)),
            "",
        )
    )


def normalize_tokens(text: str) -> list[str]:
    """Extract lowercase alphanumeric tokens for fingerprinting."""
    return _TOKEN_RE.findall(text.lower())


def content_fingerprint(title: str, description: str) -> str:
    """Compute SHA-256 fingerprint over normalized title and description tokens."""
    tokens = normalize_tokens(f"{title} {description}")
    return hashlib.sha256(" ".join(tokens).encode("utf-8")).hexdigest()


def _jaccard(tokens_a: set[str], tokens_b: set[str]) -> float:
    if not tokens_a or not tokens_b:
        return 0.0
    union = tokens_a | tokens_b
    return len(tokens_a & tokens_b) / len(union)


class DeduplicationResult(ReexistBaseModel):
    """Output of observation deduplication preserving canonical-to-duplicate mapping."""

    unique_observations: list[ProblemObservation] = Field(default_factory=list)
    duplicate_map: dict[str, list[str]] = Field(default_factory=dict)
    duplicate_count: int = Field(default=0, ge=0)


class ObservationDeduplicator:
    """Deduplicates repeated URLs, copied text, and syndicated problem reports."""

    def __init__(self, *, near_duplicate_threshold: float = 0.85) -> None:
        self._near_duplicate_threshold = near_duplicate_threshold

    def deduplicate(self, observations: list[ProblemObservation]) -> DeduplicationResult:
        """Deduplicate observations while preserving provenance of canonical items."""
        seen_urls: dict[str, ProblemObservation] = {}
        seen_hashes: dict[str, ProblemObservation] = {}
        canonical_items: list[tuple[ProblemObservation, set[str]]] = []
        duplicate_map: dict[str, list[str]] = {}
        duplicate_count = 0

        for obs in observations:
            canon_url = canonicalize_url(str(obs.source_evidence.source_url))
            fp = content_fingerprint(obs.title, obs.problem_description)
            obs_tokens = set(normalize_tokens(f"{obs.title} {obs.problem_description}"))

            matched_canonical: ProblemObservation | None = None
            if canon_url in seen_urls:
                matched_canonical = seen_urls[canon_url]
            elif fp in seen_hashes:
                matched_canonical = seen_hashes[fp]
            else:
                for existing_obs, existing_tokens in canonical_items:
                    if _jaccard(obs_tokens, existing_tokens) >= self._near_duplicate_threshold:
                        matched_canonical = existing_obs
                        break

            if matched_canonical is not None:
                duplicate_count += 1
                duplicate_map.setdefault(matched_canonical.observation_id, []).append(
                    obs.observation_id
                )
                continue

            seen_urls[canon_url] = obs
            seen_hashes[fp] = obs
            canonical_items.append((obs, obs_tokens))
            duplicate_map[obs.observation_id] = []

        return DeduplicationResult(
            unique_observations=[item[0] for item in canonical_items],
            duplicate_map=duplicate_map,
            duplicate_count=duplicate_count,
        )
