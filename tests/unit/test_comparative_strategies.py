from reexist.agent.synthesis import reconcile_evidence
from reexist.models import EvidenceRecord


def test_source_collisions_are_quarantined_and_counterevidence_is_preserved() -> None:
    evidence = EvidenceRecord(
        evidence_id="claim",
        investigation_id="run",
        source_url="https://example.org/original",
        source_type="web_page",
        claim="Integration is currently supported.",
        extract="The latest release includes integration support.",
    )
    adverse = evidence.model_copy(update={"is_contradictory": True})
    unrelated = EvidenceRecord.model_validate(
        {**evidence.model_dump(), "source_url": "https://example.org/different"}
    )
    assert reconcile_evidence([[evidence], [adverse]]) == ([adverse], [])
    records, unknowns = reconcile_evidence([[evidence], [unrelated]])
    assert records == []
    assert unknowns == ["Evidence identifier claim has conflicting source attribution."]
