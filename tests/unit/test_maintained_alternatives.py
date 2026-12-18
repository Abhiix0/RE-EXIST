from reexist.afterlife.history.successors import SuccessorAnalysis
from reexist.agent.maintained_alternatives import maintained_alternatives, successor_targets
from reexist.models import MaintenanceStatus
from reexist.models.cross_lifecycle import OpportunityRelationship


def test_successor_names_are_candidates_until_maintenance_and_capability_are_verified() -> None:
    history = SuccessorAnalysis.model_validate(
        {
            "repository": "org/old",
            "candidates": [
                {
                    "full_name": "https://github.com/org/new",
                    "html_url": "https://github.com/org/new",
                    "classification": "explicit_successor",
                    "rationale": "Linked from upstream documentation.",
                },
                {
                    "full_name": "org/fork",
                    "classification": "unmodified_fork",
                    "rationale": "No independent updates.",
                },
                {
                    "full_name": "org/retired",
                    "classification": "potentially_maintained_fork",
                    "rationale": "Was updated and is now archived.",
                    "archived": True,
                },
            ],
        }
    )
    assert successor_targets(history) == ["org/new"]
    relationship = OpportunityRelationship.model_validate(
        {
            "direction": "problem_to_repository",
            "problem_description": "Detect lockfile drift.",
            "implementation": {"repository": "org/new", "url": "https://github.com/org/new"},
            "status": "confirmed",
            "rationale": "The workflow is documented.",
            "evidence_refs": [
                {
                    "evidence_id": "readme",
                    "source_type": "documentation",
                    "source_url": "https://github.com/org/new/blob/main/README.md",
                }
            ],
        }
    )
    assert maintained_alternatives([relationship]) == []
    active = relationship.model_copy(
        update={
            "implementation": relationship.implementation.model_copy(
                update={"maintenance": MaintenanceStatus.ACTIVE}
            )
        }
    )
    assert maintained_alternatives([active, active]) == [active.implementation]
    assert maintained_alternatives([active], exclude="ORG/New") == []
