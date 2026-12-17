from reexist.afterlife.investigation.models import AfterlifeCandidateReport
from reexist.agent.problem_hypothesis import repository_problem_hypothesis
from reexist.models.cross_lifecycle import RelationshipStatus


def historic_report() -> AfterlifeCandidateReport:
    return AfterlifeCandidateReport.model_validate(
        {
            "repository": "org/tool",
            "history": {
                "repository": "org/tool",
                "timeline": {"repository": "org/tool"},
                "successors": {"repository": "org/tool"},
                "lifecycle": {
                    "repository": "org/tool",
                    "stated_purpose": "Detect lockfile drift before CI builds.",
                    "purpose_extracts": [
                        {
                            "kind": "purpose",
                            "source_url": "https://github.com/org/tool",
                            "source_label": "repository_description",
                            "extract": "Detect lockfile drift before CI builds.",
                        }
                    ],
                },
            },
        }
    )


def test_historic_purpose_creates_sourced_hypothesis_without_claiming_current_demand() -> None:
    report = historic_report()
    hypothesis = repository_problem_hypothesis(report, investigation_id="parent")
    assert hypothesis is not None
    relationship, records = hypothesis
    assert relationship.status is RelationshipStatus.PLAUSIBLE
    assert relationship.problem_description == "Detect lockfile drift before CI builds."
    assert relationship.evidence_refs == [records[0].to_reference()]
    assert records[0].investigation_id == "parent"
    assert (
        repository_problem_hypothesis(
            report.model_copy(update={"history": None}), investigation_id="parent"
        )
        is None
    )
