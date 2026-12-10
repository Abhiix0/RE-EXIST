"""Deterministic candidate filtering and investigation prioritization."""

from __future__ import annotations

import re

from reexist.afterlife.discovery.models import (
    DiscoveryCandidate,
    DiscoveryRequest,
    FilterEvaluation,
    FilterOutcome,
    RepositoryFilter,
)
from reexist.intelligence.github import GitHubRepository

_WORD_RE = re.compile(r"[a-z0-9]{3,}")


def evaluate_candidate_filters(
    repo: GitHubRepository,
    flt: RepositoryFilter,
) -> list[FilterEvaluation]:
    """Evaluate a repository against filter criteria, keeping unknowns distinct from failures."""
    evaluations: list[FilterEvaluation] = []

    if flt.languages:
        allowed = {lang.lower() for lang in flt.languages}
        if repo.language is None:
            evaluations.append(
                FilterEvaluation(
                    filter_name="language",
                    outcome=FilterOutcome.UNKNOWN,
                    reason="Primary repository language is missing.",
                )
            )
        elif repo.language.lower() in allowed:
            evaluations.append(
                FilterEvaluation(
                    filter_name="language",
                    outcome=FilterOutcome.PASSED,
                    reason=f"Language '{repo.language}' matches filter.",
                )
            )
        else:
            evaluations.append(
                FilterEvaluation(
                    filter_name="language",
                    outcome=FilterOutcome.FAILED,
                    reason=f"Language '{repo.language}' is outside {flt.languages}.",
                )
            )

    if flt.min_stars is not None and repo.stargazers_count < flt.min_stars:
        evaluations.append(
            FilterEvaluation(
                filter_name="min_stars",
                outcome=FilterOutcome.FAILED,
                reason=f"Stars ({repo.stargazers_count}) below minimum ({flt.min_stars}).",
            )
        )
    if flt.max_stars is not None and repo.stargazers_count > flt.max_stars:
        evaluations.append(
            FilterEvaluation(
                filter_name="max_stars",
                outcome=FilterOutcome.FAILED,
                reason=f"Stars ({repo.stargazers_count}) above maximum ({flt.max_stars}).",
            )
        )

    if flt.pushed_after is not None or flt.pushed_before is not None:
        if repo.pushed_at is None:
            evaluations.append(
                FilterEvaluation(
                    filter_name="activity_window",
                    outcome=FilterOutcome.UNKNOWN,
                    reason="Repository pushed_at timestamp is missing.",
                )
            )
        else:
            pushed_date = repo.pushed_at.date()
            in_after = flt.pushed_after is None or pushed_date >= flt.pushed_after
            in_before = flt.pushed_before is None or pushed_date <= flt.pushed_before
            if in_after and in_before:
                evaluations.append(
                    FilterEvaluation(
                        filter_name="activity_window",
                        outcome=FilterOutcome.PASSED,
                        reason=f"Last push {pushed_date.isoformat()} is within window.",
                    )
                )
            else:
                evaluations.append(
                    FilterEvaluation(
                        filter_name="activity_window",
                        outcome=FilterOutcome.FAILED,
                        reason=f"Last push {pushed_date.isoformat()} is outside window.",
                    )
                )

    if flt.allow_archived is False and repo.archived:
        evaluations.append(
            FilterEvaluation(
                filter_name="archived",
                outcome=FilterOutcome.FAILED,
                reason="Repository is archived and allow_archived=False.",
            )
        )
    if flt.allow_forks is False and repo.fork:
        evaluations.append(
            FilterEvaluation(
                filter_name="fork",
                outcome=FilterOutcome.FAILED,
                reason="Repository is a fork and allow_forks=False.",
            )
        )

    if flt.license_spdx or flt.require_known_license:
        spdx = repo.license.spdx_id if repo.license else None
        if not spdx or spdx.upper() == "NOASSERTION":
            evaluations.append(
                FilterEvaluation(
                    filter_name="license",
                    outcome=FilterOutcome.UNKNOWN,
                    reason="Repository SPDX license is missing or NOASSERTION.",
                )
            )
        elif flt.license_spdx and spdx.upper() not in {x.upper() for x in flt.license_spdx}:
            evaluations.append(
                FilterEvaluation(
                    filter_name="license",
                    outcome=FilterOutcome.FAILED,
                    reason=f"License '{spdx}' is not in {flt.license_spdx}.",
                )
            )
        else:
            evaluations.append(
                FilterEvaluation(
                    filter_name="license",
                    outcome=FilterOutcome.PASSED,
                    reason=f"License '{spdx}' satisfies filter.",
                )
            )

    return evaluations


def score_candidate_priority(
    candidate: DiscoveryCandidate,
    request: DiscoveryRequest,
) -> tuple[float, list[str]]:
    """Compute a deterministic investigation-priority score (0-100).

    Note: This prioritizes which candidates to investigate first; it is not the
    global opportunity score and intentionally avoids using stars as a primary proxy.
    """
    repo = candidate.repository
    score = 0.0
    reasons: list[str] = []

    if any(p.strategy_name == "explicit_repository" for p in candidate.provenance):
        score += 35.0
        reasons.append("Explicitly requested repository (+35)")

    query_text = f"{request.objective} {request.domain or ''}".lower()
    query_tokens = set(_WORD_RE.findall(query_text))
    repo_text = " ".join([repo.name, repo.description or "", " ".join(repo.topics)]).lower()
    repo_tokens = set(_WORD_RE.findall(repo_text))
    if query_tokens:
        overlap = len(query_tokens & repo_tokens) / len(query_tokens)
        relevance_pts = round(min(30.0, overlap * 30.0), 2)
        if relevance_pts > 0:
            score += relevance_pts
            reasons.append(f"Objective/domain keyword match (+{relevance_pts})")

    if (
        request.filters.languages
        and repo.language
        and repo.language.lower() in {lang.lower() for lang in request.filters.languages}
    ):
        score += 15.0
        reasons.append(f"Language match: {repo.language} (+15)")

    metadata_pts = 0.0
    if repo.description:
        metadata_pts += 5.0
    if repo.license and repo.license.spdx_id:
        metadata_pts += 5.0
    if repo.pushed_at is not None:
        metadata_pts += 5.0
    if metadata_pts > 0:
        score += metadata_pts
        reasons.append(f"Metadata availability (+{metadata_pts})")

    # Modest engagement cap so stars never dominate prioritization.
    if repo.forks_count > 0 or repo.open_issues_count > 0:
        score += 5.0
        reasons.append("Community/fork signal present (+5)")

    return min(100.0, round(score, 2)), reasons


def filter_and_prioritize_candidates(
    candidates: list[DiscoveryCandidate],
    request: DiscoveryRequest,
) -> tuple[list[DiscoveryCandidate], list[DiscoveryCandidate]]:
    """Filter candidates deterministically and sort accepted ones by investigation priority."""
    accepted: list[DiscoveryCandidate] = []
    rejected: list[DiscoveryCandidate] = []

    for candidate in candidates:
        evals = evaluate_candidate_filters(candidate.repository, request.filters)
        has_failed = any(ev.outcome == FilterOutcome.FAILED for ev in evals)
        has_unknown = any(ev.outcome == FilterOutcome.UNKNOWN for ev in evals)
        priority, reasons = score_candidate_priority(candidate, request)

        updated = candidate.model_copy(
            update={
                "filter_evaluations": evals,
                "has_unknown_metadata": has_unknown,
                "priority_score": priority,
                "priority_reasons": reasons,
            }
        )
        if has_failed:
            rejected.append(updated)
        else:
            accepted.append(updated)

    accepted.sort(key=lambda item: (-item.priority_score, item.repository.full_name.lower()))
    return accepted[: request.max_candidates], rejected
