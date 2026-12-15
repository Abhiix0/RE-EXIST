"""COMPARE strategy synthesis and traceable cross-evidence handling."""

import pytest

from reexist.agent.synthesis import CrossEvidenceSynthesizer
from reexist.models import (
    ConfidenceLevel,
    EvidenceRecord,
    InvestigationMode,
    InvestigationResult,
    InvestigationStatus,
    SourceType,
    UnifiedVerdict,
    utc_now,
)


def _result(
    mode: InvestigationMode,
    verdict: UnifiedVerdict,
    *,
    records: list[EvidenceRecord] | None = None,
    confidence: ConfidenceLevel = ConfidenceLevel.MODERATE,
) -> InvestigationResult:
    return InvestigationResult(
        request_id="request",
        mode=mode,
        status=InvestigationStatus.COMPLETED,
        summary="Fixture.",
        verdict=verdict,
        evidence=records or [],
        confidence=confidence,
        completed_at=utc_now(),
        started_at=utc_now().replace(year=2020),
    )


def _evidence(key: str, *, url: str = "https://example.org/issue", counter: bool = False):
    return EvidenceRecord(
        evidence_id=key,
        investigation_id="inv",
        source_url=url,
        source_type=SourceType.GITHUB_ISSUE,
        claim="The workflow needs a fix.",
        extract="The exposed workflow fails.",
        is_contradictory=counter,
    )


@pytest.mark.parametrize("verdict", [UnifiedVerdict.PASS, UnifiedVerdict.INVESTIGATE])
def test_agreement_preserves_shared_sources(verdict: UnifiedVerdict) -> None:
    bl = _result(InvestigationMode.BEFORELIFE, verdict, records=[_evidence("b")])
    al = _result(InvestigationMode.AFTERLIFE, verdict, records=[_evidence("a")])
    synthesis = CrossEvidenceSynthesizer().synthesize(bl, al)
    assert "Both foundations" in synthesis.rationale
    assert [ref.evidence_id for ref in synthesis.shared_evidence] == ["b"]
    assert not synthesis.uncertainties


def test_strategy_difference_is_preserved_without_inventing_factual_conflict() -> None:
    bl = _result(InvestigationMode.BEFORELIFE, UnifiedVerdict.BUILD, records=[_evidence("b")])
    al = _result(InvestigationMode.AFTERLIFE, UnifiedVerdict.REVIVE, records=[_evidence("a")])
    synthesis = CrossEvidenceSynthesizer().synthesize(bl, al)
    assert "BUILD" in synthesis.rationale and "REVIVE" in synthesis.rationale
    assert not synthesis.contradictory_evidence


def test_counterevidence_preserves_both_sides() -> None:
    bl = _result(InvestigationMode.BEFORELIFE, UnifiedVerdict.BUILD, records=[_evidence("b")])
    al = _result(
        InvestigationMode.AFTERLIFE,
        UnifiedVerdict.PASS,
        records=[_evidence("a", counter=True, url="https://example.org/counter")],
    )
    synthesis = CrossEvidenceSynthesizer().synthesize(bl, al)
    assert {ref.evidence_id for ref in synthesis.contradictory_evidence} == {"a", "b"}
    assert not synthesis.shared_evidence
    assert "remains unresolved" in synthesis.rationale


@pytest.mark.parametrize("missing", [None, ConfidenceLevel.INSUFFICIENT])
def test_missing_foundation_is_explicit(missing: ConfidenceLevel | None) -> None:
    result = _result(InvestigationMode.BEFORELIFE, UnifiedVerdict.BUILD, records=[_evidence("b")])
    afterlife = (
        _result(InvestigationMode.AFTERLIFE, UnifiedVerdict.INVESTIGATE, confidence=missing)
        if missing is not None
        else None
    )
    synthesis = CrossEvidenceSynthesizer().synthesize(result, afterlife)
    assert synthesis.uncertainties == ["AFTERLIFE has incomplete or insufficient evidence."]


def test_missing_both_sides_produces_no_invented_recommendation() -> None:
    synthesis = CrossEvidenceSynthesizer().synthesize(None, None)
    assert synthesis.beforelife_verdict is None and synthesis.afterlife_verdict is None
    assert len(synthesis.uncertainties) == 2


def test_source_url_is_part_of_shared_claim_identity() -> None:
    bl = _result(InvestigationMode.BEFORELIFE, UnifiedVerdict.BUILD, records=[_evidence("b")])
    al = _result(
        InvestigationMode.AFTERLIFE,
        UnifiedVerdict.REVIVE,
        records=[_evidence("a", url="https://example.org/distinct")],
    )
    assert not CrossEvidenceSynthesizer().synthesize(bl, al).shared_evidence
