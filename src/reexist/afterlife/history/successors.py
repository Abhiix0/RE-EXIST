"""Fork and successor classification for AFTERLIFE historical archaeology."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum

from pydantic import AnyHttpUrl, AwareDatetime, Field

from reexist.intelligence.github import GitHubFork, GitHubRepository
from reexist.models import ReexistBaseModel


class ForkClassification(StrEnum):
    """Distinguishes unmodified forks from maintained forks and explicit successors."""

    UNMODIFIED_FORK = "unmodified_fork"
    POTENTIALLY_MAINTAINED_FORK = "potentially_maintained_fork"
    EXPLICIT_SUCCESSOR = "explicit_successor"
    ALTERNATIVE_IMPLEMENTATION = "alternative_implementation"
    UNVERIFIED_RELATIONSHIP = "unverified_relationship"


class ForkCandidate(ReexistBaseModel):
    """Classified fork or referenced successor repository."""

    full_name: str = Field(min_length=1, max_length=300)
    html_url: AnyHttpUrl | None = Field(default=None)
    classification: ForkClassification
    pushed_at: AwareDatetime | None = Field(default=None)
    stargazers_count: int = Field(default=0, ge=0)
    archived: bool = Field(default=False)
    rationale: str = Field(min_length=1, max_length=500)


class SuccessorAnalysis(ReexistBaseModel):
    """Bounded analysis of forks and explicit successor references."""

    repository: str = Field(min_length=3)
    candidates: list[ForkCandidate] = Field(default_factory=list)
    has_maintained_fork: bool = Field(default=False)
    explicit_successor: str | None = Field(default=None)
    unknowns: list[str] = Field(default_factory=list)


def analyze_forks_and_successors(
    repo: GitHubRepository | None,
    *,
    repository_name: str,
    forks: list[GitHubFork] | None = None,
    explicit_successor: str | None = None,
) -> SuccessorAnalysis:
    """Classify forks without treating a fork's existence alone as a viable successor."""
    target_name = repo.full_name if repo is not None else repository_name
    upstream_pushed: datetime | None = repo.pushed_at if repo is not None else None
    candidates: list[ForkCandidate] = []
    unknowns: list[str] = []

    if explicit_successor:
        url: AnyHttpUrl | None = None
        if explicit_successor.startswith(("http://", "https://")):
            url = AnyHttpUrl(explicit_successor)
        elif "/" in explicit_successor:
            url = AnyHttpUrl(f"https://github.com/{explicit_successor}")
        candidates.append(
            ForkCandidate(
                full_name=explicit_successor,
                html_url=url,
                classification=ForkClassification.EXPLICIT_SUCCESSOR,
                rationale="Explicitly referenced as successor in repository documentation.",
            )
        )

    if forks is None:
        unknowns.append("Repository forks were not retrieved.")
    else:
        for fork in forks:
            if explicit_successor and fork.full_name.lower() == explicit_successor.lower():
                continue
            if fork.archived:
                classification = ForkClassification.UNMODIFIED_FORK
                rationale = "Fork is archived."
            elif fork.pushed_at is None or upstream_pushed is None:
                classification = ForkClassification.UNVERIFIED_RELATIONSHIP
                rationale = "Cannot compare fork activity without push timestamps."
            elif fork.pushed_at > upstream_pushed:
                classification = ForkClassification.POTENTIALLY_MAINTAINED_FORK
                rationale = (
                    f"Fork pushed ({fork.pushed_at.date().isoformat()}) more recently "
                    f"than upstream ({upstream_pushed.date().isoformat()})."
                )
            else:
                classification = ForkClassification.UNMODIFIED_FORK
                rationale = "Fork has no commits pushed after upstream's last push."

            candidates.append(
                ForkCandidate(
                    full_name=fork.full_name,
                    html_url=fork.html_url,
                    classification=classification,
                    pushed_at=fork.pushed_at,
                    stargazers_count=fork.stargazers_count,
                    archived=fork.archived,
                    rationale=rationale,
                )
            )

    has_maintained = any(
        c.classification
        in {ForkClassification.POTENTIALLY_MAINTAINED_FORK, ForkClassification.EXPLICIT_SUCCESSOR}
        for c in candidates
    )
    return SuccessorAnalysis(
        repository=target_name,
        candidates=candidates,
        has_maintained_fork=has_maintained,
        explicit_successor=explicit_successor,
        unknowns=unknowns,
    )
