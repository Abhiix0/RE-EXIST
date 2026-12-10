"""Unit tests for AFTERLIFE deterministic candidate filtering and prioritization."""

from datetime import UTC, datetime

import pytest

from reexist.afterlife.discovery import (
    CandidateProvenance,
    DiscoveryCandidate,
    DiscoveryRequest,
    FilterOutcome,
    RepositoryFilter,
    filter_and_prioritize_candidates,
)
from reexist.intelligence.github import GitHubRepository, repository_to_evidence


def _make_candidate(
    repo_id: int,
    full_name: str,
    *,
    language: str | None = "Python",
    description: str | None = "CLI tool for local development",
    stars: int = 10,
    license_spdx: str | None = "MIT",
    archived: bool = False,
) -> DiscoveryCandidate:
    repo = GitHubRepository.model_validate(
        {
            "id": repo_id,
            "name": full_name.split("/")[1],
            "full_name": full_name,
            "owner": {"login": full_name.split("/")[0]},
            "description": description,
            "html_url": f"https://github.com/{full_name}",
            "language": language,
            "topics": ["cli", "devtools"],
            "default_branch": "main",
            "created_at": "2020-01-01T00:00:00Z",
            "updated_at": "2024-01-01T00:00:00Z",
            "pushed_at": datetime(2023, 6, 1, tzinfo=UTC),
            "stargazers_count": stars,
            "forks_count": 2,
            "open_issues_count": 1,
            "archived": archived,
            "license": (
                {"key": license_spdx.lower(), "name": license_spdx, "spdx_id": license_spdx}
                if license_spdx
                else None
            ),
        }
    )
    ev = repository_to_evidence(repo, investigation_id="inv-1")
    return DiscoveryCandidate(
        repository=repo,
        provenance=[
            CandidateProvenance(
                source_url=repo.html_url,
                strategy_name="domain_keywords",
                query_used="cli",
                evidence_record=ev,
            )
        ],
    )


@pytest.mark.unit
def test_filter_keeps_unknown_metadata_and_rejects_explicit_failures() -> None:
    """Missing license yields UNKNOWN (accepted), while wrong language yields FAILED."""
    unknown_lic = _make_candidate(1, "org/unknown-lic", license_spdx=None)
    wrong_lang = _make_candidate(2, "org/wrong-lang", language="Go")
    req = DiscoveryRequest(
        investigation_id="inv-1",
        objective="Python CLI devtools",
        filters=RepositoryFilter(languages=["Python"], license_spdx=["MIT"]),
    )

    accepted, rejected = filter_and_prioritize_candidates([unknown_lic, wrong_lang], req)
    assert [c.repository.full_name for c in accepted] == ["org/unknown-lic"]
    assert accepted[0].has_unknown_metadata is True
    assert any(ev.outcome == FilterOutcome.UNKNOWN for ev in accepted[0].filter_evaluations)
    assert [c.repository.full_name for c in rejected] == ["org/wrong-lang"]


@pytest.mark.unit
def test_prioritization_does_not_rely_primarily_on_stars() -> None:
    """Relevant domain match outranks an unrelated high-star repository."""
    relevant = _make_candidate(
        1,
        "org/python-cli-devtools",
        description="Python CLI devtools utility",
        stars=15,
    )
    high_star_unrelated = _make_candidate(
        2,
        "org/unrelated",
        description="Unrelated game engine",
        stars=50000,
    )
    req = DiscoveryRequest(
        investigation_id="inv-1",
        objective="Python CLI devtools",
        domain="cli devtools",
        filters=RepositoryFilter(languages=["Python"]),
    )

    accepted, _ = filter_and_prioritize_candidates([high_star_unrelated, relevant], req)
    assert accepted[0].repository.full_name == "org/python-cli-devtools"
    assert accepted[0].priority_score > accepted[1].priority_score
