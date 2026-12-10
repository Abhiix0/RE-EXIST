"""Unit tests for AFTERLIFE shared execution budget coordination."""

import pytest

from reexist.afterlife.investigation import ExecutionBudgetCoordinator
from reexist.models import InvestigationBudget


@pytest.mark.unit
async def test_budget_coordinator_enforces_candidate_request_and_duration_limits() -> None:
    """Coordinator tracks shared candidates, requests, and injected clock duration."""
    now = [100.0]
    coord = ExecutionBudgetCoordinator(
        InvestigationBudget(max_candidates=2, max_requests=10, max_duration_seconds=30),
        clock_fn=lambda: now[0],
    )

    assert await coord.try_reserve_candidate() is True
    assert await coord.try_reserve_candidate() is True
    assert await coord.try_reserve_candidate() is False
    assert coord.snapshot().exhausted is True

    await coord.record_requests(4)
    assert coord.remaining_requests == 6

    now[0] = 135.0
    coord_dur = ExecutionBudgetCoordinator(
        InvestigationBudget(max_candidates=2, max_requests=10, max_duration_seconds=30),
        clock_fn=lambda: now[0],
    )
    now[0] = 170.0
    assert "Duration budget exhausted" in (coord_dur.exhaustion_reason() or "")
