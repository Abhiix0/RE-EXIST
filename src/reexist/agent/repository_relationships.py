"""Conservative validation of candidate implementations from repository sources."""

import re
from uuid import NAMESPACE_URL, uuid5

from reexist.afterlife.discovery.models import DiscoveryCandidate
from reexist.intelligence.github.models import GitHubFileContent
from reexist.models import EvidenceRecord, EvidenceReliability, MaintenanceStatus, SourceType
from reexist.models.cross_lifecycle import (
    OpportunityRelationship,
    RelationshipStatus,
    RepositoryImplementation,
    ResearchDirection,
    ValidatedProblem,
)

_WORDS = re.compile(r"[^\W_]+")
_IGNORED = frozenset({"and", "for", "from", "the", "tool", "tools", "with", "how", "can", "using"})
_CAPABILITY = re.compile(
    r"^\s*(?:[-*]\s+)?(?:this (?:tool|project|package) |it )"
    r"(?:can |lets you |helps you |is able to )(?P<capability>[^.!?\n]+)[.!?]?",
    re.IGNORECASE | re.MULTILINE,
)
_QUALIFIED = re.compile(
    r"\b(?:not|without|planned|future|cannot|except|only|todo|unsupported|eventually)\b",
    re.IGNORECASE,
)


def _terms(value: str) -> set[str]:
    return {word for word in _WORDS.findall(value.casefold()) if len(word) > 2} - _IGNORED


def _documented_capability(problem: ValidatedProblem, text: str) -> str | None:
    required = _terms(problem.cluster.canonical_title)
    if len(required) < 3:
        return None
    for match in _CAPABILITY.finditer(text):
        line = match[0].strip()
        if required <= _terms(match["capability"]) and not _QUALIFIED.search(line):
            return line[:5000]
    return None


def assess_repository_relationship(
    problem: ValidatedProblem,
    candidate: DiscoveryCandidate,
    *,
    investigation_id: str,
    readme: GitHubFileContent | None = None,
) -> tuple[OpportunityRelationship, list[EvidenceRecord]]:
    """Confirm narrow documented capability claims and retain lexical hypotheses."""
    repository = candidate.repository
    evidence = [candidate.provenance[0].evidence_record] if candidate.provenance else []
    source_ref = evidence[0].to_reference() if evidence else None
    implementation = RepositoryImplementation(
        repository=repository.full_name,
        url=repository.html_url,
        purpose=repository.description,
        maintenance=(
            MaintenanceStatus.ARCHIVED if repository.archived else MaintenanceStatus.UNKNOWN
        ),
        evidence_refs=[source_ref] if source_ref else [],
    )
    lexical_overlap = _terms(problem.cluster.canonical_title) & _terms(
        " ".join([repository.name, repository.description or "", *repository.topics])
    )
    status = RelationshipStatus.UNSUPPORTED
    rationale = "Available repository sources do not establish overlap with the reported workflow."
    uncertainties = ["Implementation coverage and suitability are unverified."]
    if len(lexical_overlap) >= 2:
        status = RelationshipStatus.PLAUSIBLE
        rationale = "Repository metadata overlaps with the problem terminology."
    refs = [source_ref] if source_ref else []
    if (
        readme
        and readme.html_url
        and readme.html_url.host == repository.html_url.host
        and (readme.html_url.path or "")
        .casefold()
        .startswith(f"/{repository.full_name.casefold()}/")
        and not readme.truncated_or_oversized
        and readme.decoded_text
        and (claim := _documented_capability(problem, readme.decoded_text))
    ):
        key = uuid5(NAMESPACE_URL, f"{investigation_id}:{readme.html_url}:{readme.sha}:{claim}")
        documentation = EvidenceRecord(
            evidence_id=str(key),
            investigation_id=investigation_id,
            source_url=readme.html_url,
            source_type=SourceType.DOCUMENTATION,
            claim="Repository documentation describes the reported workflow capability.",
            extract=claim,
            reliability=EvidenceReliability.MODERATE,
        )
        evidence.append(documentation)
        refs.append(documentation.to_reference())
        status = RelationshipStatus.CONFIRMED
        rationale = "Repository documentation directly describes the required workflow capability."
        uncertainties = ["Documented capability has not been verified through execution."]
    return (
        OpportunityRelationship(
            direction=ResearchDirection.PROBLEM_TO_REPOSITORY,
            problem_description=problem.cluster.summary,
            problem_id=problem.cluster.cluster_id,
            implementation=implementation,
            status=status,
            rationale=rationale,
            evidence_refs=refs,
            uncertainties=uncertainties,
        ),
        evidence,
    )
