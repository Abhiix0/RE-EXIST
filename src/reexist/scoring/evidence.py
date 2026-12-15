"""Evidence selection for deterministic assessment."""

from __future__ import annotations

from collections.abc import Iterable
from urllib.parse import urlsplit

from reexist.models import ClaimEpistemicStatus, EvidenceRecord, EvidenceReliability

_TRUST = {
    EvidenceReliability.HIGH: 3,
    EvidenceReliability.MODERATE: 2,
    EvidenceReliability.LOW: 1,
    EvidenceReliability.UNKNOWN: 0,
}


def independent_records(records: Iterable[EvidenceRecord]) -> list[EvidenceRecord]:
    """Count observed or inferred evidence once per source, author or copied extract."""
    qualified = [
        item
        for item in records
        if item.epistemic_status
        in {
            ClaimEpistemicStatus.VERIFIED_OBSERVATION,
            ClaimEpistemicStatus.REASONABLE_INFERENCE,
        }
    ]
    qualified.sort(
        key=lambda item: (
            -_TRUST[item.reliability],
            item.epistemic_status is not ClaimEpistemicStatus.VERIFIED_OBSERVATION,
            str(item.source_url),
            item.evidence_id,
        )
    )
    seen: set[tuple[str, str]] = set()
    unique: list[EvidenceRecord] = []
    for item in qualified:
        metadata = item.metadata
        url = str(metadata.canonical_url or item.source_url) if metadata else str(item.source_url)
        keys = {("source", url.rstrip("/")), ("id", item.evidence_id)}
        if metadata and metadata.author_handle:
            keys.add(("author", f"{urlsplit(url).hostname}/{metadata.author_handle.casefold()}"))
        if metadata and metadata.content_hash:
            keys.add(("hash", metadata.content_hash))
        normalized = " ".join(item.extract.casefold().split())
        if len(normalized) >= 24:
            keys.add(("extract", normalized))
        if not seen.intersection(keys):
            unique.append(item)
        seen.update(keys)
    return unique


def reliable_observation(item: EvidenceRecord) -> bool:
    """Treat provenance and reliability as separate from opportunity strength."""
    return (
        item.epistemic_status is ClaimEpistemicStatus.VERIFIED_OBSERVATION
        and item.reliability in {EvidenceReliability.HIGH, EvidenceReliability.MODERATE}
    )
