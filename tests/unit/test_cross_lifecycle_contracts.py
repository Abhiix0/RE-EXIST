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
