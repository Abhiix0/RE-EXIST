"""Exercise shared assessment through the public orchestrator and persistence."""

import asyncio
from contextlib import asynccontextmanager
from datetime import UTC, datetime

import pytest
from tests.integration.test_afterlife_pipeline import _make_gh_transport

from reexist.afterlife.investigation import open_investigation_pipeline
from reexist.agent import AgentOrchestrator
from reexist.intelligence.github import GitHubConfig
from reexist.memory import InvestigationRepository, SQLiteDatabase
from reexist.models import (
    CompetitorAssessment,
    ConfidenceLevel,
    DemandAssessment,
    EvidenceRecord,
    EvidenceReliability,
    FeasibilityAssessment,
    FeasibilityStatus,
    InvestigationBudget,
    InvestigationMode,
    InvestigationRequest,
    InvestigationResult,
    InvestigationStatus,
    OpportunityAssessment,
    ProblemCluster,
    SourceType,
    UnifiedVerdict,
)

_DATE = datetime(2026, 8, 1, tzinfo=UTC)


def _findings(
    request: InvestigationRequest,
    *,
    negative: bool = False,
    licensed: bool = True,
    with_evidence: bool = True,
) -> InvestigationResult:
    mode = request.mode
    evidence = (
        [
            EvidenceRecord.model_validate(
                {
                    "evidence_id": f"{mode.value}-{i}",
                    "investigation_id": mode.value,
                    "source_url": f"https://example.org/{mode.value}/{i}",
                    "source_type": SourceType.FORUM if i % 2 else SourceType.GITHUB_ISSUE,
                    "claim": f"Need this compatibility fix in {mode.value} deployment {i}.",
                    "extract": (
                        f"Operator {i} reports using in production on {mode.value} Python systems."
                    ),
                    "reliability": EvidenceReliability.HIGH,
                    "published_at": _DATE,
                    "is_contradictory": negative,
                }
            )
            for i in range(5)
        ]
        if with_evidence
        else []
    )
    refs = [item.to_reference() for item in evidence]
    feasibility = FeasibilityAssessment(
        status=FeasibilityStatus.FEASIBLE,
        technical_summary="Tested architecture with bounded requirements.",
        is_license_compatible=licensed,
        estimated_effort="1-5 days",
        evidence_refs=refs[:2],
    )
    assessment = None
    if mode is InvestigationMode.BEFORELIFE and evidence:
        assessment = OpportunityAssessment(
            primary_cluster=ProblemCluster(
                cluster_id="primary",
                canonical_title="Compatibility fix",
                summary="A compatibility gap affects multiple systems.",
                member_problem_ids=["problem"],
                independent_source_count=5,
                representative_evidence_refs=refs,
            ),
            demand=DemandAssessment(
                cluster_id="primary",
                independent_reports=5,
                evidence_diversity_count=2,
                recency_summary="Current reports.",
                latest_evidence_at=_DATE,
                is_unresolved=True,
                demand_signal_strength=ConfidenceLevel.HIGH,
                demand_rationale="Independent operators identified a recurring compatibility gap.",
                supporting_evidence_refs=refs,
            ),
            competitors=CompetitorAssessment(
                market_saturation_summary="Evaluated available workarounds.",
                defensible_gaps=["Deployment compatibility"],
                existing_solutions_sufficient=False,
                evidence_refs=refs[:1],
            ),
            feasibility=feasibility,
        )
    return InvestigationResult(
        request_id=request.request_id,
        mode=mode,
        status=InvestigationStatus.COMPLETED,
        summary="Fixture findings",
        verdict=UnifiedVerdict.BUILD
        if mode is InvestigationMode.BEFORELIFE
        else UnifiedVerdict.REVIVE,
        feasibility=feasibility if evidence else None,
        evidence=evidence,
        beforelife_assessment=assessment,
        started_at=_DATE,
        completed_at=_DATE,
    )


class _Pipeline:
    def __init__(self, **options):
        self.options = options

    async def investigate(self, request):
        return _findings(request, **self.options)


def _factory(*, entered=None, **options):
    @asynccontextmanager
    async def factory(request):
        if entered is not None:
            entered.append(request)
        yield _Pipeline(**options)

    return factory


@asynccontextmanager
async def _broken(_request):
    raise RuntimeError("internal diagnostic contains fixture secret")
    yield


@pytest.mark.integration
@pytest.mark.parametrize(
    ("mode", "expected", "calls"),
    [
        (InvestigationMode.BEFORELIFE, UnifiedVerdict.BUILD, 1),
        (InvestigationMode.AFTERLIFE, UnifiedVerdict.REVIVE, 1),
        (InvestigationMode.EXPLORE, UnifiedVerdict.BUILD, 2),
        (InvestigationMode.COMPARE, UnifiedVerdict.BUILD, 2),
    ],
)
async def test_all_modes_get_consistent_assessments(mode, expected, calls) -> None:
    entered = []
    request = InvestigationRequest(mode=mode, objective="Compare compatibility options")
    result = await AgentOrchestrator().investigate(
        request,
        beforelife_factory=_factory(entered=entered),
        afterlife_factory=_factory(entered=entered),
    )
    assert result.mode is mode
    assert len(entered) == calls
    assert result.status is InvestigationStatus.COMPLETED
    assert result.verdict is expected
    assert result.score_breakdown is not None
    assert result.confidence_assessment is not None
    assert result.opportunity_verdict is not None
    assert result.opportunity_score == result.score_breakdown.weighted_total
    assert (
        result.confidence
        is result.confidence_assessment.level
        is result.opportunity_verdict.confidence
    )
    assert result.verdict is result.opportunity_verdict.verdict
    assert result.opportunity_verdict.key_evidence_refs
    assert result.completed_at >= result.started_at
    assert bool(result.comparison_synthesis) == (mode is InvestigationMode.COMPARE)
    assert {ref.evidence_id for ref in result.opportunity_verdict.key_evidence_refs} <= {
        item.evidence_id for item in result.evidence
    }


@pytest.mark.integration
@pytest.mark.parametrize("mode", [InvestigationMode.EXPLORE, InvestigationMode.COMPARE])
async def test_context_entry_failure_preserves_survivor_assessment(mode) -> None:
    request = InvestigationRequest(mode=mode, objective="Recover options despite failed provider")
    result = await AgentOrchestrator().investigate(
        request, beforelife_factory=_broken, afterlife_factory=_factory()
    )
    assert result.status is InvestigationStatus.PARTIAL
    assert result.partial_info.incomplete_stages == ["BEFORELIFE"]
    assert len(result.evidence) == 5
    assert result.verdict is UnifiedVerdict.REVIVE
    assert result.confidence is ConfidenceLevel.MODERATE
    assert result.opportunity_score is not None
    assert result.errors[0].component == "beforelife"
    assert "fixture secret" not in result.model_dump_json()


@pytest.mark.integration
async def test_one_foundations_license_does_not_gate_other_strategy() -> None:
    request = InvestigationRequest(
        mode=InvestigationMode.COMPARE, objective="Compare license limits"
    )
    result = await AgentOrchestrator().investigate(
        request, beforelife_factory=_factory(), afterlife_factory=_factory(licensed=False)
    )
    assert result.verdict is UnifiedVerdict.BUILD
    assert (
        result.opportunity_verdict is not None
        and result.opportunity_verdict.eligibility_gate_passed
    )
    assert result.feasibility is not None and result.feasibility.is_license_compatible is True


@pytest.mark.integration
async def test_compare_counterevidence_caps_final_confidence() -> None:
    request = InvestigationRequest(
        mode=InvestigationMode.COMPARE, objective="Compare disputed demand"
    )
    result = await AgentOrchestrator().investigate(
        request, beforelife_factory=_factory(), afterlife_factory=_factory(negative=True)
    )
    assert result.verdict is UnifiedVerdict.INVESTIGATE
    assert result.confidence is ConfidenceLevel.INSUFFICIENT
    assert result.comparison_synthesis is not None
    assert len(result.comparison_synthesis.contradictory_evidence) == 5


@pytest.mark.integration
@pytest.mark.parametrize(
    "budget", [InvestigationBudget(max_requests=1), InvestigationBudget(max_tokens=1400)]
)
async def test_unsplittable_budget_does_not_double_allocate(budget) -> None:
    entered = []
    request = InvestigationRequest(
        mode=InvestigationMode.COMPARE, objective="Inspect within budget", budget=budget
    )
    result = await AgentOrchestrator().investigate(
        request,
        beforelife_factory=_factory(entered=entered),
        afterlife_factory=_factory(entered=entered),
    )
    assert len(entered) == 1
    assert entered[0].budget == budget
    assert result.partial_info.budget_exhausted
    assert result.status is InvestigationStatus.PARTIAL
    assert result.score_breakdown is not None


@pytest.mark.integration
async def test_cancellation_keeps_finished_evidence_without_actionable_verdict() -> None:
    waiting = asyncio.Event()
    finished = asyncio.Event()

    class WaitingPipeline:
        async def investigate(self, request):
            waiting.set()
            await asyncio.Future()

    @asynccontextmanager
    async def beforelife(request):
        yield _Pipeline()
        finished.set()

    @asynccontextmanager
    async def afterlife(_request):
        yield WaitingPipeline()

    request = InvestigationRequest(mode=InvestigationMode.EXPLORE, objective="Compare and cancel")
    task = asyncio.create_task(
        AgentOrchestrator().investigate(
            request, beforelife_factory=beforelife, afterlife_factory=afterlife
        )
    )
    await asyncio.wait_for(waiting.wait(), 2)
    await asyncio.wait_for(finished.wait(), 2)
    task.cancel()
    result = await task
    assert result.status is InvestigationStatus.CANCELLED
    assert result.verdict is UnifiedVerdict.INVESTIGATE
    assert len(result.evidence) == 5


@pytest.mark.integration
async def test_real_afterlife_entry_point_is_scored_without_foundation_changes() -> None:
    request = InvestigationRequest(
        mode=InvestigationMode.AFTERLIFE,
        objective="Inspect dormant Python package",
        target_repository="org/tool",
    )

    def factory(subrequest):
        return open_investigation_pipeline(
            subrequest,
            github=GitHubConfig(token=None),
            transport_factory=lambda _: _make_gh_transport(),
        )

    result = await AgentOrchestrator().investigate(request, afterlife_factory=factory)
    assert result.evidence
    assert result.status in {InvestigationStatus.COMPLETED, InvestigationStatus.PARTIAL}
    assert result.score_breakdown is not None
    assert result.confidence_assessment is not None
    assert result.opportunity_verdict is not None


@pytest.mark.integration
async def test_compare_assessments_round_trip_in_existing_repository(tmp_path) -> None:
    request = InvestigationRequest(
        mode=InvestigationMode.COMPARE, objective="Persist build versus revive"
    )
    result = await AgentOrchestrator().investigate(
        request, beforelife_factory=_factory(), afterlife_factory=_factory()
    )
    db = SQLiteDatabase(tmp_path / "scoring.sqlite3")
    db.initialize()
    try:
        repository = InvestigationRepository(db)
        repository.save_result(request, result)
        restored = repository.get_result(result.investigation_id)
    finally:
        db.close()
    assert restored is not None
    assert restored.score_breakdown == result.score_breakdown
    assert restored.confidence_assessment == result.confidence_assessment
    assert restored.opportunity_verdict == result.opportunity_verdict
    assert restored.comparison_synthesis == result.comparison_synthesis
    assert [item.evidence_id for item in restored.evidence] == [
        item.evidence_id for item in result.evidence
    ]
