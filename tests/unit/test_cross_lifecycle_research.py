import httpx
import pytest
from test_repository_search import problem_result

from reexist.agent.cross_lifecycle_research import CrossLifecycleRepositoryResearch
from reexist.agent.repository_search import validated_problem
from reexist.intelligence.github import GitHubClient, GitHubConfig
from reexist.models import InvestigationRequest
from reexist.models.cross_lifecycle import RelationshipStatus


@pytest.mark.asyncio
async def test_repository_research_preserves_archived_candidate_within_request_limit() -> None:
    paths: list[str] = []

    def respond(request: httpx.Request) -> httpx.Response:
        paths.append(request.url.path)
        return httpx.Response(
            200,
            json={
                "id": 1,
                "owner": {"login": "org"},
                "name": "tool",
                "full_name": "org/tool",
                "description": "Detect lockfile drift",
                "archived": True,
                "html_url": "https://github.com/org/tool",
                "default_branch": "main",
                "created_at": "2020-01-01T00:00:00Z",
                "updated_at": "2021-01-01T00:00:00Z",
            },
        )

    request = InvestigationRequest(
        mode="explore",
        objective="Reproducible builds",
        budget={"max_candidates": 1, "max_requests": 2},
    )
    problem = validated_problem(problem_result())
    assert problem is not None

    def fixture(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/readme"):
            paths.append(request.url.path)
            return httpx.Response(404, json={"message": "Not Found"})
        return respond(request)

    async with GitHubClient(GitHubConfig(), http_transport=httpx.MockTransport(fixture)) as gh:
        result = await CrossLifecycleRepositoryResearch(gh).discover(
            request, problem, successors=("org/tool", "org/tool")
        )
        assert gh.requests_used == 2
    assert paths == ["/repos/org/tool", "/repos/org/tool/readme"]
    assert len(result.discovery.relationships) == 1
    assert result.discovery.relationships[0].status is RelationshipStatus.PLAUSIBLE
    assert result.evidence
    assert result.discovery.maintained_alternatives == []


@pytest.mark.asyncio
async def test_repository_seed_follows_current_problem_to_a_maintained_successor() -> None:
    from base64 import b64encode
    from datetime import UTC, datetime

    from test_problem_hypothesis import historic_report

    from reexist.afterlife.history.successors import ForkCandidate, ForkClassification
    from reexist.models import InvestigationMode, InvestigationResult
    from reexist.models.cross_lifecycle import SurvivingProblemStatus

    # The original was abandoned, but the current report and successor are independent sources.
    report = historic_report()
    assert report.history is not None
    report.history.successors = report.history.successors.model_copy(
        update={
            "candidates": [
                ForkCandidate(
                    full_name="This project moved to org/maintained.",
                    classification=ForkClassification.EXPLICIT_SUCCESSOR,
                    rationale="Upstream documentation links to a successor.",
                )
            ]
        }
    )
    paths: list[str] = []
    as_of = datetime(2026, 1, 1, tzinfo=UTC)
    evidence_time = datetime(2025, 12, 15, tzinfo=UTC)

    def fixture(request: httpx.Request) -> httpx.Response:
        paths.append(request.url.path)
        if request.url.path.endswith("/readme"):
            text = b"This tool can detect lockfile drift before CI builds."
            return httpx.Response(
                200,
                json={
                    "name": "README.md",
                    "path": "README.md",
                    "sha": "abcd1234",
                    "size": len(text),
                    "type": "file",
                    "encoding": "base64",
                    "content": b64encode(text).decode("ascii"),
                    "html_url": "https://github.com/org/maintained/blob/main/README.md",
                },
            )
        if request.url.path.endswith("/commits"):
            return httpx.Response(
                200,
                json=[
                    {
                        "sha": "abcdef1234",
                        "author": {"login": "maintainer"},
                        "commit": {
                            "message": "Improve lockfile comparisons",
                            "author": {"name": "Maintainer", "date": evidence_time.isoformat()},
                        },
                    }
                ],
            )
        return httpx.Response(
            200,
            json={
                "id": 99,
                "owner": {"login": "org"},
                "name": "maintained",
                "full_name": "org/maintained",
                "html_url": "https://github.com/org/maintained",
                "default_branch": "main",
                "created_at": "2020-01-01T00:00:00Z",
                "updated_at": evidence_time.isoformat(),
                "pushed_at": evidence_time.isoformat(),
            },
        )

    async def investigate(child: InvestigationRequest) -> InvestigationResult:
        assert child.mode is InvestigationMode.BEFORELIFE
        assert child.objective == "Detect lockfile drift before CI builds."
        assert child.budget.max_requests == 7
        result = problem_result()
        result.evidence[0].published_at = evidence_time
        return result

    problem_request = InvestigationRequest(
        mode="compare", objective="Compare", created_at=as_of, budget={"max_requests": 7}
    )
    repository_request = problem_request.model_copy(
        update={
            "budget": problem_request.budget.model_copy(
                update={"max_requests": 3, "max_candidates": 1}
            )
        }
    )
    async with GitHubClient(GitHubConfig(), http_transport=httpx.MockTransport(fixture)) as gh:
        discovery, findings = await CrossLifecycleRepositoryResearch(
            gh
        ).research_repository_problem(repository_request, problem_request, report, investigate)

    assert findings is not None
    assert paths == [
        "/repos/org/maintained",
        "/repos/org/maintained/readme",
        "/repos/org/maintained/commits",
    ]
    assert discovery.discovery.relationships[0].surviving_problem is SurvivingProblemStatus.CURRENT
    assert discovery.discovery.relationships[1].status is RelationshipStatus.CONFIRMED
    assert [item.repository for item in discovery.discovery.maintained_alternatives] == [
        "org/maintained"
    ]


@pytest.mark.asyncio
async def test_cancellation_keeps_an_already_verified_candidate() -> None:
    import asyncio

    from reexist.agent.cross_lifecycle_research import LinkedResearchCancelled

    def fixture(request: httpx.Request) -> httpx.Response:
        slug = request.url.path.split("/")[3]
        if request.url.path.endswith("/readme"):
            if slug == "second":
                raise asyncio.CancelledError
            return httpx.Response(404, json={"message": "Not Found"})
        return httpx.Response(
            200,
            json={
                "id": 1 if slug == "first" else 2,
                "owner": {"login": "org"},
                "name": slug,
                "full_name": f"org/{slug}",
                "description": "Detect lockfile drift",
                "archived": True,
                "html_url": f"https://github.com/org/{slug}",
                "default_branch": "main",
                "created_at": "2020-01-01T00:00:00Z",
                "updated_at": "2021-01-01T00:00:00Z",
            },
        )

    request = InvestigationRequest(
        mode="compare",
        objective="Reproducible builds",
        budget={"max_requests": 4, "max_candidates": 2},
    )
    problem = validated_problem(problem_result())
    assert problem is not None
    async with GitHubClient(GitHubConfig(), http_transport=httpx.MockTransport(fixture)) as gh:
        with pytest.raises(LinkedResearchCancelled) as caught:
            await CrossLifecycleRepositoryResearch(gh).discover(
                request, problem, successors=("org/first", "org/second")
            )
    relationships = caught.value.findings.discovery.relationships
    assert [item.implementation.repository for item in relationships] == ["org/first"]
    assert caught.value.findings.evidence
    assert caught.value.findings.incomplete
