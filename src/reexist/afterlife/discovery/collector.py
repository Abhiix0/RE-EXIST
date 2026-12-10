"""Repository candidate collection using the read-only GitHub client."""

from __future__ import annotations

import asyncio

from pydantic import ValidationError

from reexist.afterlife.discovery.models import (
    CandidateProvenance,
    DiscoveryCandidate,
    DiscoveryDiagnostics,
    DiscoveryRequest,
    SearchStrategy,
)
from reexist.intelligence.github import (
    GitHubBudgetExhaustedError,
    GitHubClient,
    GitHubClientError,
    GitHubRepository,
    repository_to_evidence,
    to_investigation_error,
)
from reexist.models import InvestigationError, utc_now


def _upsert_candidate(
    by_id: dict[int, DiscoveryCandidate],
    repo: GitHubRepository,
    *,
    investigation_id: str,
    strategy_name: str,
    query_used: str,
) -> None:
    retrieved_at = utc_now()
    evidence = repository_to_evidence(
        repo,
        investigation_id=investigation_id,
        retrieved_at=retrieved_at,
    )
    provenance = CandidateProvenance(
        source_url=repo.html_url,
        retrieved_at=retrieved_at,
        strategy_name=strategy_name,
        query_used=query_used,
        evidence_record=evidence,
    )
    if repo.id in by_id:
        by_id[repo.id].provenance.append(provenance)
    else:
        by_id[repo.id] = DiscoveryCandidate(
            repository=repo,
            provenance=[provenance],
        )


async def collect_candidates(
    client: GitHubClient,
    request: DiscoveryRequest,
    strategies: list[SearchStrategy],
) -> tuple[list[DiscoveryCandidate], DiscoveryDiagnostics, list[InvestigationError], list[str]]:
    """Collect and deduplicate repository candidates across explicit targets and search."""
    by_id: dict[int, DiscoveryCandidate] = {}
    errors: list[InvestigationError] = []
    unknowns: list[str] = []
    strategies_executed: list[str] = []
    incomplete_searches: list[str] = []
    warnings: list[str] = []
    total_raw = 0
    search_cap_hit = False
    budget_exhausted = False
    start_requests = client.requests_used

    for slug in request.target_repositories:
        if client.remaining_budget <= 0:
            budget_exhausted = True
            break
        try:
            repo = await client.get_repository(slug)
            total_raw += 1
            _upsert_candidate(
                by_id,
                repo,
                investigation_id=request.investigation_id,
                strategy_name="explicit_repository",
                query_used=slug,
            )
        except asyncio.CancelledError:
            raise
        except GitHubBudgetExhaustedError as exc:
            budget_exhausted = True
            errors.append(to_investigation_error(exc, component="afterlife.discovery.collector"))
            unknowns.append(f"Explicit target {slug} could not be fetched (budget exhausted).")
            break
        except (GitHubClientError, ValidationError, ValueError) as exc:
            errors.append(to_investigation_error(exc, component="afterlife.discovery.collector"))
            unknowns.append(f"Target repository {slug} could not be retrieved.")

    if request.target_repositories:
        strategies_executed.append("explicit_repository")

    for strategy in strategies:
        if client.remaining_budget <= 0 or budget_exhausted:
            budget_exhausted = True
            break
        try:
            result = await client.search_repositories(
                strategy.query,
                sort=strategy.sort,
                order=strategy.order,
                max_pages=strategy.max_pages,
                max_results=strategy.max_results,
            )
            strategies_executed.append(strategy.name)
            total_raw += len(result.items)

            if result.incomplete_results:
                incomplete_searches.append(strategy.name)
                warnings.append(f"GitHub reported incomplete_results for '{strategy.name}'.")
            if result.total_count > 1000:
                search_cap_hit = True
                warnings.append(
                    f"Search '{strategy.name}' matched {result.total_count} repos (>1000 API cap)."
                )

            for repo in result.items:
                _upsert_candidate(
                    by_id,
                    repo,
                    investigation_id=request.investigation_id,
                    strategy_name=strategy.name,
                    query_used=strategy.query,
                )
        except asyncio.CancelledError:
            raise
        except GitHubBudgetExhaustedError as exc:
            budget_exhausted = True
            errors.append(to_investigation_error(exc, component="afterlife.discovery.collector"))
            unknowns.append(f"Search strategy '{strategy.name}' stopped due to budget exhaustion.")
            break
        except (GitHubClientError, ValidationError, ValueError) as exc:
            errors.append(to_investigation_error(exc, component="afterlife.discovery.collector"))
            unknowns.append(f"Search strategy '{strategy.name}' failed; partial results kept.")

    diagnostics = DiscoveryDiagnostics(
        strategies_executed=strategies_executed,
        total_raw_candidates=total_raw,
        deduplicated_candidates=len(by_id),
        incomplete_searches=incomplete_searches,
        search_cap_hit=search_cap_hit,
        requests_used=client.requests_used - start_requests,
        budget_exhausted=budget_exhausted,
        warnings=warnings,
    )
    return list(by_id.values()), diagnostics, errors, unknowns
