"""Unit tests for AFTERLIFE evidence aggregation."""

import pytest
from pydantic import AnyUrl

from reexist.afterlife.investigation import aggregate_evidence
from reexist.models import ClaimEpistemicStatus, EvidenceRecord, SourceType


@pytest.mark.unit
def test_aggregate_evidence_deduplicates_by_id_and_preserves_epistemic_status() -> None:
    """Deduplicates by evidence_id without altering epistemic status."""
    ev1 = EvidenceRecord(
        evidence_id="ev-1",
        investigation_id="inv-1",
        source_url=AnyUrl("https://github.com/org/repo"),
        source_type=SourceType.GITHUB_REPO,
        claim="Verified claim",
        extract="Extract 1",
        epistemic_status=ClaimEpistemicStatus.VERIFIED_OBSERVATION,
    )
    ev2 = EvidenceRecord(
        evidence_id="ev-2",
        investigation_id="inv-1",
        source_url=AnyUrl("https://osv.dev/vulnerability/GHSA-1"),
        source_type=SourceType.OSV_ADVISORY,
        claim="Inferred claim",
        extract="Extract 2",
        epistemic_status=ClaimEpistemicStatus.REASONABLE_INFERENCE,
    )
    records, refs = aggregate_evidence([ev1], [ev1, ev2])
    assert [r.evidence_id for r in records] == ["ev-1", "ev-2"]
    assert records[1].epistemic_status == ClaimEpistemicStatus.REASONABLE_INFERENCE
    assert [r.evidence_id for r in refs] == ["ev-1", "ev-2"]
