from reexist.evidence.references import EvidenceIndex
from reexist.models import EvidenceRecord, EvidenceReference, SourceType


def test_reference_validates_identity_and_rejects_ambiguous_records() -> None:
    record = EvidenceRecord(
        evidence_id="record",
        investigation_id="run",
        source_url="https://github.com/acme/tool/issues/1",
        source_type=SourceType.GITHUB_ISSUE,
        claim="A workflow needs a fix",
        extract="The export fails",
    )
    reference = record.to_reference("The original workflow report")
    index = EvidenceIndex([record, record.model_copy()])
    assert index.resolve(reference) == record
    for changes in (
        {"source_url": "https://github.com/acme/tool/issues/2"},
        {"source_type": SourceType.GITHUB_PR},
        {"evidence_id": "absent"},
    ):
        mismatched = EvidenceReference.model_validate({**reference.model_dump(), **changes})
        assert index.resolve(mismatched) is None

    conflicting = record.model_copy(update={"claim": "Another claim"})
    assert EvidenceIndex([record, conflicting]).resolve(reference) is None
