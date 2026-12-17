"""Identify candidates from historical successors and verified active alternatives."""

from collections.abc import Iterable

from reexist.afterlife.history.successors import ForkClassification, SuccessorAnalysis
from reexist.intelligence.github.models import parse_repo_slug
from reexist.models import MaintenanceStatus
from reexist.models.cross_lifecycle import (
    OpportunityRelationship,
    RelationshipStatus,
    RepositoryImplementation,
)


def successor_targets(history: SuccessorAnalysis) -> list[str]:
    """Select plausible successor repositories for independent verification."""
    targets: dict[str, str] = {}
    for candidate in history.candidates:
        if candidate.archived or candidate.classification not in {
            ForkClassification.EXPLICIT_SUCCESSOR,
            ForkClassification.POTENTIALLY_MAINTAINED_FORK,
        }:
            continue
        value = candidate.full_name
        if candidate.html_url and candidate.html_url.host == "github.com":
            value = (candidate.html_url.path or "").strip("/")
        try:
            owner, repo = parse_repo_slug(value)
        except ValueError:
            continue
        slug = f"{owner}/{repo}"
        if slug.casefold() != history.repository.casefold():
            targets.setdefault(slug.casefold(), slug)
    return list(targets.values())


def maintained_alternatives(
    relationships: Iterable[OpportunityRelationship],
    *,
    exclude: str | None = None,
) -> list[RepositoryImplementation]:
    """Keep documented workflow matches with independently assessed active maintenance."""
    alternatives: dict[str, RepositoryImplementation] = {}
    for relationship in relationships:
        implementation = relationship.implementation
        key = implementation.repository.casefold()
        if (
            relationship.status is RelationshipStatus.CONFIRMED
            and implementation.maintenance is MaintenanceStatus.ACTIVE
            and key != (exclude or "").casefold()
        ):
            alternatives.setdefault(key, implementation)
    return list(alternatives.values())
