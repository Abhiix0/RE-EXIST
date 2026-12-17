"""Offline acceptance through orchestration and the existing SQLite repository."""

from pathlib import Path

import pytest
from tests.fixtures import make_evidence_record, make_partial_result
from tests.integration.test_scoring_integration import _factory

from reexist.agent import AgentOrchestrator
from reexist.dossiers import OpportunityDossier, assemble_dossier, render_json, render_markdown
from reexist.memory import InvestigationRepository, SQLiteDatabase
from reexist.models import InvestigationMode, InvestigationRequest, InvestigationStatus


@pytest.mark.integration
@pytest.mark.parametrize("mode", [InvestigationMode.EXPLORE, InvestigationMode.COMPARE])
async def test_combined_agent_dossier_exports_from_persisted_results(mode, tmp_path: Path) -> None:
    request = InvestigationRequest(mode=mode, objective="Compare deployment compatibility options")
    result = await AgentOrchestrator().investigate(
        request, beforelife_factory=_factory(), afterlife_factory=_factory(negative=True)
    )
    in_memory = assemble_dossier(result, objective=request.objective)
    db = SQLiteDatabase(tmp_path / "dossiers.sqlite3")
    db.initialize()
    try:
        repo = InvestigationRepository(db)
        repo.save_result(request, result)
        saved = repo.get_result(result.investigation_id)
    finally:
        db.close()

    assert saved is not None
    dossier = assemble_dossier(saved, objective=request.objective)
    assert OpportunityDossier.model_validate_json(render_json(dossier)) == dossier
    assert dossier.creation is not None
    assert dossier.comparison is not None
    assert dossier.comparison.coverage == "both_foundations_completed"
    assert dossier.opportunity_score == result.opportunity_score
    assert dossier.confidence == result.confidence
    assert dossier.recommendation == in_memory.recommendation
    assert [(e.evidence_id, e.source_url, e.retrieved_at) for e in dossier.evidence] == [
        (e.evidence_id, e.source_url, e.retrieved_at) for e in in_memory.evidence
    ]
    assert any(item.is_contradictory for item in dossier.evidence)
    assert not dossier.evidence_issues
    markdown = render_markdown(dossier)
    assert "Strategy comparison" in markdown
    assert "BEFORELIFE creation" in markdown
    assert "Counterevidence" in markdown
    if mode is InvestigationMode.COMPARE:
        assert "Contradictory evidence" in markdown
    else:
        assert "Unavailable in this investigation result" in markdown


@pytest.mark.integration
@pytest.mark.parametrize(
    "status",
    [InvestigationStatus.PARTIAL, InvestigationStatus.CANCELLED, InvestigationStatus.FAILED],
)
def test_incomplete_exports_keep_observations_and_status(status: InvestigationStatus) -> None:
    investigation_id = "partial-fixture"
    result = make_partial_result(
        investigation_id=investigation_id,
        status=status,
        evidence=[make_evidence_record(investigation_id=investigation_id)],
        verdict=None,
    )
    dossier = assemble_dossier(result)
    restored = OpportunityDossier.model_validate_json(render_json(dossier))
    assert restored.status is status
    assert restored.recommendation is None
    assert restored.evidence[0].evidence_id == "ev-001"
    assert restored.partial_info.incomplete_stages == result.partial_info.incomplete_stages
    markdown = render_markdown(restored)
    assert f"**Status** — {status.value}" in markdown
    assert "Strategy** — Unrecorded" in markdown
    assert "ev-001" in markdown


@pytest.mark.integration
async def test_insufficient_combined_evidence_produces_a_complete_but_uncertain_report() -> None:
    request = InvestigationRequest(
        mode=InvestigationMode.COMPARE, objective="Compare sparse findings"
    )
    result = await AgentOrchestrator().investigate(
        request,
        beforelife_factory=_factory(with_evidence=False),
        afterlife_factory=_factory(with_evidence=False),
    )
    dossier = assemble_dossier(result)
    assert dossier.comparison is not None
    assert dossier.comparison.coverage == "both_foundations_completed"
    assert dossier.comparison.synthesis is not None
    assert dossier.comparison.synthesis.uncertainties
    assert dossier.confidence.value == "insufficient"
    assert dossier.recommendation is not None
    assert dossier.recommendation.strategy.value == "investigate"
    assert dossier.opportunity_score is None
    assert not dossier.evidence
    assert "No source records available." in render_markdown(dossier)
