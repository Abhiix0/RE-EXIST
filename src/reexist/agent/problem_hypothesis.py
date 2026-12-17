"""Establish a research hypothesis from a repository's stated purpose."""

from uuid import NAMESPACE_URL, uuid5

from pydantic import AnyHttpUrl

from reexist.afterlife.investigation.models import AfterlifeCandidateReport
from reexist.intelligence.github.models import parse_repo_slug
from reexist.models import EvidenceRecord, EvidenceReliability, MaintenanceStatus, SourceType
from reexist.models.cross_lifecycle import (
    OpportunityRelationship,
    RelationshipStatus,
    RepositoryImplementation,
    ResearchDirection,
)


def repository_problem_hypothesis(
    report: AfterlifeCandidateReport, *, investigation_id: str
) -> tuple[OpportunityRelationship, list[EvidenceRecord]] | None:
    """Keep historical purpose sourced and current demand open for research."""
    if report.history is None:
        return None
    history = report.history.lifecycle
    purpose = history.stated_purpose
    if not purpose or len(purpose) < 3 or not history.purpose_extracts:
        return None
    try:
        owner, repo = parse_repo_slug(report.repository)
    except ValueError:
        return None
    evidence = [
        EvidenceRecord(
            evidence_id=str(
                uuid5(NAMESPACE_URL, f"{investigation_id}:{extract.source_url}:{extract.extract}")
            ),
            investigation_id=investigation_id,
            source_url=extract.source_url,
            source_type=(
                SourceType.GITHUB_REPO
                if extract.source_label == "repository_description"
                else SourceType.DOCUMENTATION
            ),
            claim="The project states this purpose.",
            extract=extract.extract,
            epistemic_status=extract.epistemic_status,
            reliability=EvidenceReliability.MODERATE,
        )
        for extract in history.purpose_extracts
    ]
    refs = [item.to_reference() for item in evidence]
    return (
        OpportunityRelationship(
            direction=ResearchDirection.REPOSITORY_TO_PROBLEM,
            problem_description=purpose,
            implementation=RepositoryImplementation(
                repository=report.repository,
                url=AnyHttpUrl(f"https://github.com/{owner}/{repo}"),
                purpose=purpose,
                maintenance=report.dormancy.status
                if report.dormancy
                else MaintenanceStatus.UNKNOWN,
                evidence_refs=refs,
            ),
            status=RelationshipStatus.PLAUSIBLE,
            rationale="The project's stated purpose identifies a workflow for further research.",
            evidence_refs=refs,
            uncertainties=["Current demand and the adequacy of current alternatives are unknown."],
        ),
        evidence,
    )
