import pytest
from pydantic import ValidationError

from reexist.models.cross_lifecycle import OpportunityRelationship, RelationshipStatus


def test_relationship_requires_sources_for_confirmation() -> None:
    payload = {
        "direction": "repository_to_problem",
        "problem_description": "Validate lockfile parity in local development.",
        "implementation": {"repository": "org/tool", "url": "https://github.com/org/tool"},
        "rationale": "Purpose overlaps with the reported workflow.",
        "status": "plausible",
    }
    relationship = OpportunityRelationship.model_validate(payload)
    assert relationship.status is RelationshipStatus.PLAUSIBLE
    assert (
        OpportunityRelationship.model_validate_json(relationship.model_dump_json()) == relationship
    )
    with pytest.raises(ValidationError, match="requires supporting evidence"):
        OpportunityRelationship.model_validate({**payload, "status": "confirmed"})


def test_strategy_assessment_preserves_blockers_without_requiring_a_score() -> None:
    from reexist.models.investigation import StrategyAssessment

    payload = {
        "strategy": "revive",
        "foundation": "afterlife",
        "applicability": "blocked",
        "rationale": "Redistribution permission was denied.",
        "blockers": ["Redistribution denied"],
        "unknowns": ["Replacement component effort"],
    }
    assessment = StrategyAssessment.model_validate(payload)
    assert assessment.score is None
    assert StrategyAssessment.model_validate_json(assessment.model_dump_json()) == assessment
    with pytest.raises(ValidationError, match="cannot have hard blockers"):
        StrategyAssessment.model_validate({**payload, "applicability": "eligible"})


def test_legacy_investigation_results_default_to_no_comparison_details() -> None:
    from reexist.models import InvestigationResult

    legacy = {
        "request_id": "legacy",
        "mode": "afterlife",
        "status": "partial",
        "summary": "Only maintenance findings were available.",
        "partial_info": {"is_partial": True},
    }
    result = InvestigationResult.model_validate(legacy)
    assert result.cross_lifecycle is None
    assert result.strategy_assessments == []
    assert InvestigationResult.model_validate_json(result.model_dump_json()) == result
