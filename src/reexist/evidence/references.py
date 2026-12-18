"""Canonical source matching for investigation evidence references."""

from collections.abc import Iterable

from reexist.models.evidence import EvidenceRecord, EvidenceReference


def matches_reference(record: EvidenceRecord, reference: EvidenceReference) -> bool:
    return (
        record.evidence_id == reference.evidence_id
        and record.source_url == reference.source_url
        and record.source_type is reference.source_type
    )


class EvidenceIndex:
    """Resolve references only when the identified record is unambiguous."""

    def __init__(self, evidence: Iterable[EvidenceRecord]) -> None:
        self._records: dict[str, EvidenceRecord] = {}
        self._ambiguous: set[str] = set()
        for record in evidence:
            previous = self._records.setdefault(record.evidence_id, record)
            if previous != record:
                self._ambiguous.add(record.evidence_id)

    def resolve(self, reference: EvidenceReference) -> EvidenceRecord | None:
        record = self._records.get(reference.evidence_id)
        if (
            record is not None
            and reference.evidence_id not in self._ambiguous
            and matches_reference(record, reference)
        ):
            return record
        return None
