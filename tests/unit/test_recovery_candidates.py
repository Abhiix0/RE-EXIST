import pytest

from reexist.agent.recovery_candidates import investigate_recovery_candidate
from reexist.models import InvestigationMode, InvestigationRequest, InvestigationResult
from reexist.models.cross_lifecycle import OpportunityRelationship


@pytest.mark.asyncio
async def test_recovery_inspects_confirmed_dormant_candidate_with_child_allocation() -> None:
    request = InvestigationRequest(
        mode="explore",
        objective="Reproducible builds",
        budget={"max_requests": 5, "max_candidates": 3},
    )
    relationship = OpportunityRelationship.model_validate(
        {
            "direction": "problem_to_repository",
            "problem_description": "Detect lockfile drift before builds.",
            "implementation": {
                "repository": "org/tool",
                "url": "https://github.com/org/tool",
                "maintenance": "archived",
            },
            "status": "confirmed",
            "rationale": "The documentation describes the precise capability.",
            "evidence_refs": [
                {
                    "evidence_id": "readme",
                    "source_url": "https://github.com/org/tool/blob/main/README.md",
                    "source_type": "documentation",
                }
            ],
        }
    )
    calls = []

    async def inspect(child: InvestigationRequest) -> InvestigationResult:
        calls.append(child)
        return InvestigationResult.model_validate(
            {
                "request_id": child.request_id,
                "mode": "afterlife",
                "status": "partial",
                "summary": "License permission is unknown.",
                "partial_info": {"is_partial": True},
                "unknowns": ["License permission"],
            }
        )

    plausible = relationship.model_copy(update={"status": "plausible"})
    assert await investigate_recovery_candidate(request, [plausible], inspect) is None
    result = await investigate_recovery_candidate(request, [relationship], inspect)
    assert result is not None and result.unknowns == ["License permission"]
    (child,) = calls
    assert child.mode is InvestigationMode.AFTERLIFE
    assert child.target_repository == "org/tool"
    assert child.budget.max_candidates == 1
    assert child.budget.max_requests == 5
    assert child.request_id == request.request_id
