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
