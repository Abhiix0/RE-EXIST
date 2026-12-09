"""Reusable contract builders for RE:EXIST test suites."""

from datetime import UTC, datetime

from pydantic import AnyUrl

from reexist.models import (
    AlternativeSolution,
    ClaimEpistemicStatus,
    ConfidenceLevel,
    ErrorSeverity,
    EvidenceRecord,
    EvidenceReliability,
    FeasibilityAssessment,
    FeasibilityStatus,
    InvestigationBudget,
    InvestigationError,
    InvestigationMode,
    InvestigationRequest,
    InvestigationResult,
    InvestigationStatus,
    MaintenanceStatus,
    PartialResultInfo,
    Risk,
    RiskSeverity,
    SourceType,
    UnifiedVerdict,
)


def make_budget(**overrides: object) -> InvestigationBudget:
    """Build a valid InvestigationBudget with optional overrides."""
    return InvestigationBudget.model_validate(
        {
            "max_duration_seconds": 180,
            "max_requests": 25,
            "max_tokens": 50_000,
            "max_candidates": 5,
            "allow_paid_providers": False,
            **overrides,
        }
    )


def make_request(
    mode: InvestigationMode = InvestigationMode.BEFORELIFE,
    **overrides: object,
) -> InvestigationRequest:
    """Build a valid InvestigationRequest for BEFORELIFE or AFTERLIFE."""
    payload: dict[str, object] = {
        "request_id": "req-001",
        "mode": mode,
        "objective": "Investigate local-first Python developer tooling opportunities.",
        "domain": "devtools",
        "languages": ["python"],
        "constraints": ["no paid infrastructure"],
        "budget": make_budget(),
    }
    if mode == InvestigationMode.AFTERLIFE:
        payload["target_repository"] = "example-org/dormant-tool"
    payload.update(overrides)
    return InvestigationRequest.model_validate(payload)


def make_evidence_record(**overrides: object) -> EvidenceRecord:
    """Build a valid, source-traceable EvidenceRecord."""
    return EvidenceRecord.model_validate(
        {
            "evidence_id": "ev-001",
            "investigation_id": "inv-001",
            "source_url": AnyUrl("https://github.com/example-org/dormant-tool/issues/42"),
            "source_type": SourceType.GITHUB_ISSUE,
            "retrieved_at": datetime(2026, 12, 9, 10, 0, tzinfo=UTC),
            "published_at": datetime(2026, 11, 1, 8, 30, tzinfo=UTC),
            "claim": "Users repeatedly request Python 3.12 compatibility.",
            "extract": "Is there any plan to support Python 3.12+? Current wheel fails.",
            "epistemic_status": ClaimEpistemicStatus.VERIFIED_OBSERVATION,
            "reliability": EvidenceReliability.HIGH,
            **overrides,
        }
    )


def make_completed_result(
    mode: InvestigationMode = InvestigationMode.AFTERLIFE,
    **overrides: object,
) -> InvestigationResult:
    """Build a valid completed InvestigationResult."""
    evidence = make_evidence_record()
    ref = evidence.to_reference("Supports surviving user demand")
    started = datetime(2026, 12, 9, 10, 0, tzinfo=UTC)
    completed = datetime(2026, 12, 9, 10, 2, tzinfo=UTC)
    return InvestigationResult.model_validate(
        {
            "investigation_id": "inv-001",
            "request_id": "req-001",
            "mode": mode,
            "status": InvestigationStatus.COMPLETED,
            "summary": "Dormant repository with clear Python 3.12 demand and MIT license.",
            "verdict": UnifiedVerdict.REVIVE
            if mode == InvestigationMode.AFTERLIFE
            else UnifiedVerdict.BUILD,
            "verdict_rationale": "Verified demand with manageable recovery scope.",
            "confidence": ConfidenceLevel.MODERATE,
            "opportunity_score": 74.5,
            "feasibility": FeasibilityAssessment(
                status=FeasibilityStatus.CONDITIONALLY_FEASIBLE,
                technical_summary="Requires updating setup.py to pyproject.toml and Python 3.12.",
                is_license_compatible=True,
                license_name="MIT",
                blockers=[],
                unknown_factors=["Test suite pass rate on Windows"],
                estimated_effort="1-2 weeks",
                evidence_refs=[ref],
            ),
            "alternatives": [
                AlternativeSolution(
                    name="modern-alt",
                    url=AnyUrl("https://github.com/example-org/modern-alt"),
                    maintenance_status=MaintenanceStatus.ACTIVE,
                    summary="Active alternative lacking offline mode.",
                    strengths=["Python 3.12 support"],
                    gaps=["Requires cloud account"],
                    evidence_refs=[ref],
                )
            ],
            "risks": [
                Risk(
                    title="Unverified Windows compatibility",
                    description="CI history only covers Linux.",
                    severity=RiskSeverity.MEDIUM,
                    mitigation="Run test suite on Windows in isolated environment.",
                    is_blocker=False,
                    evidence_refs=[ref],
                )
            ],
            "evidence": [evidence],
            "unknowns": ["Maintainer willingness to transfer ownership"],
            "started_at": started,
            "completed_at": completed,
            **overrides,
        }
    )


def make_partial_result(**overrides: object) -> InvestigationResult:
    """Build a valid partial InvestigationResult preserving evidence and errors."""
    evidence = make_evidence_record()
    return InvestigationResult.model_validate(
        {
            "investigation_id": "inv-partial-001",
            "request_id": "req-002",
            "mode": InvestigationMode.BEFORELIFE,
            "status": InvestigationStatus.PARTIAL,
            "summary": "Initial demand collected; alternative scan hit request budget.",
            "verdict": UnifiedVerdict.INVESTIGATE,
            "confidence": ConfidenceLevel.LOW,
            "evidence": [evidence],
            "unknowns": ["Completeness of commercial alternatives"],
            "errors": [
                InvestigationError(
                    code="BUDGET_EXHAUSTED",
                    message="Reached max_requests=25 during alternative discovery.",
                    component="beforelife.alternatives",
                    severity=ErrorSeverity.RECOVERABLE,
                    retryable=False,
                )
            ],
            "partial_info": PartialResultInfo(
                is_partial=True,
                completed_stages=["problem_discovery", "demand_validation"],
                incomplete_stages=["alternative_discovery", "scoring"],
                reason="Request budget exhausted",
                budget_exhausted=True,
            ),
            **overrides,
        }
    )

