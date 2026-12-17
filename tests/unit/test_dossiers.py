"""Dossier contracts and deterministic assembly."""

import pytest
from pydantic import ValidationError

from reexist.dossiers import OpportunityDossier
from reexist.models import InvestigationMode


@pytest.mark.parametrize("mode", list(InvestigationMode))
def test_dossier_contract_accepts_each_mode_with_absent_assessments(mode) -> None:
    data = {
        "investigation_id": "inv-1",
        "request_id": "req-1",
        "mode": mode,
        "status": "partial",
        "executive_summary": "Partial investigation.",
        "started_at": "2026-12-17T10:00:00Z",
        "confidence": "insufficient",
    }
    dossier = OpportunityDossier.model_validate(data)
    assert dossier.mode is mode
    assert dossier.opportunity_score is None
    assert dossier.recommendation is None
    assert OpportunityDossier.model_validate_json(dossier.model_dump_json()) == dossier
    with pytest.raises(ValidationError, match="schema_version"):
        OpportunityDossier.model_validate({**data, "schema_version": 2})


@pytest.mark.parametrize("mode", [InvestigationMode.EXPLORE, InvestigationMode.COMPARE])
def test_combined_dossier_preserves_synthesis_and_coverage(mode) -> None:
    from tests.fixtures import make_completed_result
    from tests.unit.test_scoring import _assessment

    from reexist.dossiers import assemble_dossier
    from reexist.models import InvestigationStatus, PartialResultInfo, UnifiedVerdict
    from reexist.models.investigation import ComparisonSynthesis

    result = make_completed_result(mode=mode)
    result.beforelife_assessment = _assessment(result.evidence)
    result.partial_info = PartialResultInfo(completed_stages=["BEFORELIFE", "AFTERLIFE"])
    conflicting = result.evidence[0].model_copy(
        update={"evidence_id": "ev-adverse", "is_contradictory": True}
    )
    result.evidence.append(conflicting)
    if mode is InvestigationMode.COMPARE:
        result.comparison_synthesis = ComparisonSynthesis(
            rationale="Both proposals depend on unresolved compatibility findings.",
            beforelife_verdict=UnifiedVerdict.BUILD,
            afterlife_verdict=UnifiedVerdict.REVIVE,
            shared_evidence=[result.evidence[0].to_reference()],
            contradictory_evidence=[conflicting.to_reference()],
            uncertainties=["Compatibility evidence conflicts."],
        )
    dossier = assemble_dossier(result, target_repository="example-org/dormant-tool")
    assert dossier.creation is not None
    assert dossier.comparison is not None
    assert dossier.comparison.coverage == "both_foundations_completed"
    assert dossier.comparison.synthesis == result.comparison_synthesis
    assert dossier.recovery == []
    assert dossier.creation.risks == []
    assert any(item.is_contradictory for item in dossier.evidence)

    partial = result.model_copy(
        update={
            "status": InvestigationStatus.PARTIAL,
            "partial_info": PartialResultInfo(
                is_partial=True, incomplete_stages=["AFTERLIFE"], completed_stages=["BEFORELIFE"]
            ),
        }
    )
    report = assemble_dossier(partial)
    assert report.comparison is not None
    assert report.comparison.coverage == "incomplete"


def test_dossier_reconciles_duplicates_conflicts_and_wrong_source_tuples() -> None:
    from tests.fixtures import make_completed_result

    from reexist.dossiers import assemble_dossier
    from reexist.models import EvidenceReference, ScoreBreakdown, ScoreDimension, SourceType

    result = make_completed_result()
    original = result.evidence[0]
    conflict = original.model_copy(update={"evidence_id": "conflict"})
    foreign = original.model_copy(
        update={"evidence_id": "foreign", "investigation_id": "different-investigation"}
    )
    adverse = original.model_copy(update={"evidence_id": "adverse", "is_contradictory": True})
    result.evidence.extend(
        [
            original.model_copy(deep=True),
            conflict,
            conflict.model_copy(update={"claim": "A different claim for the same evidence ID."}),
            foreign,
            adverse,
        ]
    )
    assert result.feasibility is not None
    result.feasibility.evidence_refs = [
        original.to_reference(),
        original.to_reference(),
        conflict.to_reference(),
        EvidenceReference(
            evidence_id="adverse", source_url=original.source_url, source_type=SourceType.OTHER
        ),
        EvidenceReference(
            evidence_id=original.evidence_id,
            source_url="https://example.org/wrong-source",
            source_type=original.source_type,
        ),
        EvidenceReference(
            evidence_id="missing", source_url=original.source_url, source_type=original.source_type
        ),
    ]
    result.score_breakdown = ScoreBreakdown(
        dimension_rationales={
            ScoreDimension.DEMAND_EVIDENCE: "Observed demand. Evidence: ev-001, conflict, missing."
        }
    )
    dossier = assemble_dossier(result)
    assert [item.evidence_id for item in dossier.evidence] == ["ev-001", "adverse"]
    assert dossier.evidence[0].retrieved_at == original.retrieved_at
    assert dossier.evidence[1].is_contradictory
    assert dossier.feasibility is not None
    assert dossier.feasibility.evidence_refs == [original.to_reference()]
    assert {issue.reason for issue in dossier.evidence_issues} == {
        "duplicate_record",
        "foreign_record",
        "ambiguous_id",
        "source_mismatch",
        "missing",
    }
    assert dossier.score_breakdown is not None
    assert (
        dossier.score_breakdown.dimension_rationales[ScoreDimension.DEMAND_EVIDENCE]
        == "Observed demand. Evidence: ev-001."
    )
    assert OpportunityDossier.model_validate_json(dossier.model_dump_json()) == dossier
    assert len(result.evidence) == 6


def test_markdown_is_deterministic_and_escapes_untrusted_source_text() -> None:
    from tests.fixtures import make_completed_result

    from reexist.dossiers import assemble_dossier, render_markdown
    from reexist.models import ScoreBreakdown

    result = make_completed_result(score_breakdown=ScoreBreakdown(demand_evidence_score=70))
    result.summary = "Review\n# unexpected heading <img src=x> [jump](javascript:example)\u202e"
    result.evidence[0].extract = "Reference https://public.example/source?token=example-secret"
    dossier = assemble_dossier(result)
    markdown = render_markdown(dossier)
    assert render_markdown(dossier) == markdown
    assert "Preliminary proposal" in markdown
    assert "Demand evidence · 25% weight** — 70/100" in markdown
    assert "2026-12-09T10:00:00+00:00" in markdown
    assert "https://github.com/example-org/dormant-tool/issues/42" in markdown
    assert "ev-001" in markdown
    assert "example-secret" not in markdown
    assert "<img" not in markdown
    assert "\n# unexpected" not in markdown
    assert "[jump](javascript" not in markdown
    assert "\u202e" not in markdown


def test_json_redacts_credentials_and_keeps_evidence_references_valid() -> None:
    import json

    from tests.fixtures import make_completed_result

    from reexist.dossiers import assemble_dossier, render_json
    from reexist.models import InvestigationError

    raw_url = (
        "https://example-user:example-password@example.org/issue"
        "?access_token=example-query-secret&view=raw#token=example-fragment-secret"
    )
    result = make_completed_result()
    record = result.evidence[0]
    record = type(record).model_validate(
        {
            **record.model_dump(mode="json"),
            "source_url": raw_url,
            "claim": "Unicode claim 雪",
        }
    )
    result.evidence = [record]
    assert result.feasibility is not None
    result.feasibility.evidence_refs = [record.to_reference()]
    result.alternatives = []
    result.errors.append(
        InvestigationError(
            code="TEST_PROVIDER_ERROR",
            component="fixture",
            message="Internal response example-private-body.",
            details={"token": "example-private-config"},
        )
    )

    dossier = assemble_dossier(result)
    payload = render_json(dossier)
    assert render_json(dossier) == payload
    parsed = OpportunityDossier.model_validate(json.loads(payload))
    assert parsed.schema_version == 1
    assert parsed.evidence[0].claim == "Unicode claim 雪"
    assert parsed.evidence[0].retrieved_at == record.retrieved_at
    assert parsed.feasibility is not None
    assert parsed.feasibility.evidence_refs == [parsed.evidence[0].to_reference()]
    assert "view=raw" in str(parsed.evidence[0].source_url)
    assert "TEST_PROVIDER_ERROR" in payload
    for secret in (
        "example-user",
        "example-password",
        "example-query-secret",
        "example-fragment-secret",
        "example-private-body",
        "example-private-config",
    ):
        assert secret not in payload
    assert str(dossier.evidence[0].source_url) == raw_url


def test_common_assembly_preserves_assessment_authority_without_rescoring() -> None:
    from tests.fixtures import make_completed_result

    from reexist.dossiers import assemble_dossier
    from reexist.models import OpportunityVerdict, ScoreBreakdown, UnifiedVerdict

    result = make_completed_result(opportunity_score=None)
    preliminary = assemble_dossier(result, objective="Review recovery feasibility.")
    assert preliminary.investigation_id == result.investigation_id
    assert preliminary.objective == "Review recovery feasibility."
    assert preliminary.recommendation is not None
    assert preliminary.recommendation.basis == "preliminary"
    assert preliminary.opportunity_score is None
    assert preliminary.next_actions
    assert preliminary.evidence == result.evidence
    assert preliminary.evidence[0] is not result.evidence[0]

    resolved = result.model_copy(
        update={
            "verdict": UnifiedVerdict.INVESTIGATE,
            "opportunity_score": 56,
            "score_breakdown": ScoreBreakdown(weighted_total=56),
            "opportunity_verdict": OpportunityVerdict(
                verdict=UnifiedVerdict.INVESTIGATE,
                rationale="Review the gaps in the available evidence.",
                confidence=result.confidence,
                key_evidence_refs=[result.evidence[0].to_reference()],
            ),
        }
    )
    dossier = assemble_dossier(resolved)
    assert dossier.recommendation is not None
    assert dossier.recommendation.basis == "shared_agent"
    assert dossier.recommendation.strategy is UnifiedVerdict.INVESTIGATE
    assert dossier.opportunity_score == 56
    assert dossier.score_breakdown == resolved.score_breakdown
    assert assemble_dossier(resolved) == dossier


@pytest.mark.asyncio
async def test_recovery_presents_actual_detailed_report_and_saved_fallback() -> None:
    from tests.fixtures import make_request
    from tests.integration.test_afterlife_pipeline import _make_gh_transport

    from reexist.afterlife.investigation import AfterlifePipeline, to_shared_investigation_result
    from reexist.dossiers import assemble_dossier, render_json, render_markdown
    from reexist.intelligence.github import GitHubClient

    request = make_request(
        mode=InvestigationMode.AFTERLIFE, target_repository="org/tool", domain=None
    )
    async with GitHubClient(http_transport=_make_gh_transport()) as client:
        output = await AfterlifePipeline(client).run_detailed(request)
    result = to_shared_investigation_result(request, output)
    dossier = assemble_dossier(result, target_repository="org/tool", afterlife_details=output)
    repository = dossier.recovery[0]
    assert repository.repository == "org/tool"
    assert repository.source_url is not None
    assert repository.maintenance is not None
    assert repository.surviving_demand is not None
    assert repository.feasibility == result.feasibility
    assert {section.title for section in repository.sections} >= {
        "Repository history",
        "Technical archaeology",
        "Licensing",
        "Surviving demand",
    }
    assert dossier.recommendation is not None
    assert dossier.recommendation.basis == "preliminary"

    saved = assemble_dossier(result, target_repository="org/tool")
    assert saved.recovery[0].feasibility == result.feasibility
    assert saved.recovery[0].maintenance is None
    assert saved.recovery[0].sections == []
    assert saved.recovery[0].roadmap == []
    assert OpportunityDossier.model_validate_json(render_json(dossier)) == dossier
    markdown = render_markdown(dossier)
    assert "AFTERLIFE recovery" in markdown
    assert "Technical archaeology" in markdown
    assert "License eligibility" in markdown
    assert "Preliminary proposal" in markdown


def test_creation_uses_existing_problem_assessment_and_detailed_workflow() -> None:
    from tests.fixtures import make_completed_result
    from tests.unit.test_scoring import _assessment

    from reexist.beforelife.discovery.models import DiscoveryStrategyKind, ProblemObservation
    from reexist.beforelife.pipeline import BeforelifeInvestigationOutput
    from reexist.dossiers import assemble_dossier

    result = make_completed_result(mode=InvestigationMode.BEFORELIFE)
    assessment = _assessment(result.evidence)
    assessment.key_assumptions.append("Offline workflows remain important.")
    result.beforelife_assessment = assessment
    details = BeforelifeInvestigationOutput(
        investigation_id=result.investigation_id,
        request_id=result.request_id,
        observations=[
            ProblemObservation(
                observation_id="one",
                strategy=next(iter(DiscoveryStrategyKind)),
                title="Scripts break when offline",
                problem_description="Developers cannot start routine offline scripts.",
                affected_workflow="Running local development scripts",
                relevant_users="Python maintainers",
                source_evidence=result.evidence[0],
            )
        ],
    )
    saved = assemble_dossier(result)
    assert saved.creation is not None
    assert saved.creation.observed_workflows == []
    dossier = assemble_dossier(result, beforelife_details=details)
    assert dossier.opportunity_id == assessment.opportunity_id
    assert dossier.creation is not None
    assert dossier.creation.problem == assessment.primary_cluster
    assert dossier.creation.demand == assessment.demand
    assert dossier.creation.competitors == assessment.competitors
    assert [item.detail for item in dossier.creation.observed_workflows] == [
        "Running local development scripts",
        "Python maintainers",
    ]
    assert dossier.assumptions[0].detail == "Offline workflows remain important."
    with pytest.raises(ValueError, match="belong"):
        assemble_dossier(
            result,
            beforelife_details=details.model_copy(
                update={"request_id": "another-request"},
            ),
        )
