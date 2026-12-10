"""Shared execution budget coordinator across AFTERLIFE investigation stages."""

from __future__ import annotations

import asyncio
import time
from collections.abc import Callable

from pydantic import Field

from reexist.models import InvestigationBudget, ReexistBaseModel
from reexist.tools.budget import RequestBudgetTracker


class BudgetSnapshot(ReexistBaseModel):
    """Point-in-time snapshot of consumed investigation budget."""

    requests_used: int = Field(ge=0)
    max_requests: int = Field(ge=1)
    candidates_investigated: int = Field(ge=0)
    max_candidates: int = Field(ge=1)
    elapsed_seconds: float = Field(ge=0.0)
    max_duration_seconds: int = Field(ge=1)
    files_inspected: int = Field(ge=0)
    bytes_inspected: int = Field(ge=0)
    response_bytes: int = Field(default=0, ge=0)
    exhausted: bool = Field(default=False)
    exhaustion_reason: str | None = Field(default=None)


class ResponseByteBudget:
    """Bound the response bytes accepted by one investigation event loop."""

    def __init__(self, max_bytes: int) -> None:
        if max_bytes < 1:
            raise ValueError("Investigation response byte limit must be positive.")
        self.max_bytes = max_bytes
        self.used = 0
        self.exhausted = False

    def accept(self, size: int) -> bool:
        """Reserve response bytes without an asynchronous yield."""
        if self.exhausted or self.used + size > self.max_bytes:
            self.exhausted = True
            return False
        self.used += size
        self.exhausted = self.used >= self.max_bytes
        return True


class ExecutionBudgetCoordinator:
    """Coordinates shared request, candidate, duration, file, and byte budgets."""

    def __init__(
        self,
        budget: InvestigationBudget,
        *,
        clock_fn: Callable[[], float] = time.monotonic,
        max_files: int = 50,
        max_bytes: int = 1_000_000,
        request_tracker: RequestBudgetTracker | None = None,
        response_budget: ResponseByteBudget | None = None,
    ) -> None:
        self.budget = budget
        self._clock_fn = clock_fn
        self._start_time = clock_fn()
        self._lock = asyncio.Lock()
        self._requests_used = 0
        self._request_tracker = request_tracker
        self._response_budget = response_budget
        self._candidates_investigated = 0
        self._candidate_limit_hit = False
        self._files_inspected = 0
        self._bytes_inspected = 0
        self._max_files = max_files
        self._max_bytes = max_bytes

    @property
    def elapsed_seconds(self) -> float:
        """Elapsed wall-clock seconds since coordinator initialization."""
        return max(0.0, self._clock_fn() - self._start_time)

    @property
    def remaining_requests(self) -> int:
        """Remaining shared outbound requests."""
        return max(0, self.budget.max_requests - self.requests_used)

    @property
    def requests_used(self) -> int:
        """Transport usage when attached to a composed investigation."""
        if self._request_tracker is not None:
            return self._request_tracker.requests_used
        return self._requests_used

    @property
    def remaining_candidates(self) -> int:
        """Remaining candidate slots."""
        return max(0, self.budget.max_candidates - self._candidates_investigated)

    @property
    def remaining_files(self) -> int:
        """Remaining files available for static inspection."""
        return max(0, self._max_files - self._files_inspected)

    @property
    def remaining_bytes(self) -> int:
        """Remaining bytes available for static inspection."""
        return max(0, self._max_bytes - self._bytes_inspected)

    def exhaustion_reason(self) -> str | None:
        """Return a human-readable exhaustion reason if any limit is reached, else None."""
        if self.remaining_requests == 0:
            return f"Request budget exhausted ({self.budget.max_requests})."
        if self._response_budget is not None and self._response_budget.exhausted:
            return f"Response byte budget exhausted ({self._response_budget.max_bytes})."
        if self._candidate_limit_hit:
            return f"Candidate budget exhausted ({self.budget.max_candidates})."
        if self.elapsed_seconds >= self.budget.max_duration_seconds:
            return f"Duration budget exhausted ({self.budget.max_duration_seconds}s)."
        if self._files_inspected >= self._max_files:
            return f"Inspected file budget exhausted ({self._max_files})."
        if self._bytes_inspected >= self._max_bytes:
            return f"Inspected byte budget exhausted ({self._max_bytes})."
        return None

    async def try_reserve_candidate(self) -> bool:
        """Attempt to reserve one candidate slot under the shared budget."""
        async with self._lock:
            if self.elapsed_seconds >= self.budget.max_duration_seconds:
                return False
            if self._candidates_investigated >= self.budget.max_candidates:
                self._candidate_limit_hit = True
                return False
            if self.remaining_requests == 0:
                return False
            if self._response_budget is not None and self._response_budget.exhausted:
                return False
            self._candidates_investigated += 1
            return True

    async def record_requests(self, delta: int) -> None:
        """Record outbound requests consumed by a provider."""
        if delta <= 0:
            return
        async with self._lock:
            self._requests_used += delta

    async def record_inspection(self, *, files: int = 0, total_bytes: int = 0) -> None:
        """Record inspected static files and bytes."""
        async with self._lock:
            self._files_inspected += max(0, files)
            self._bytes_inspected += max(0, total_bytes)

    def snapshot(self) -> BudgetSnapshot:
        """Return a thread/async-safe summary snapshot of budget usage."""
        reason = self.exhaustion_reason()
        return BudgetSnapshot(
            requests_used=self.requests_used,
            max_requests=self.budget.max_requests,
            candidates_investigated=self._candidates_investigated,
            max_candidates=self.budget.max_candidates,
            elapsed_seconds=round(self.elapsed_seconds, 3),
            max_duration_seconds=self.budget.max_duration_seconds,
            files_inspected=self._files_inspected,
            bytes_inspected=self._bytes_inspected,
            response_bytes=self._response_budget.used if self._response_budget is not None else 0,
            exhausted=reason is not None,
            exhaustion_reason=reason,
        )
