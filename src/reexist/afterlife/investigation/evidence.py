"""Evidence aggregation and provenance preservation across AFTERLIFE stages."""

from __future__ import annotations

from reexist.models import EvidenceRecord, EvidenceReference


def aggregate_evidence(
    *record_lists: list[EvidenceRecord],
) -> tuple[list[EvidenceRecord], list[EvidenceReference]]:
    """Deduplicate EvidenceRecords by stable evidence_id while preserving epistemic status."""
    seen: set[str] = set()
    aggregated: list[EvidenceRecord] = []

    for records in record_lists:
        for rec in records:
            if rec.evidence_id in seen:
                continue
            seen.add(rec.evidence_id)
            aggregated.append(rec)

    refs = [rec.to_reference() for rec in aggregated]
    return aggregated, refs
