"""Investigation-wide runtime request budget tracking for RE:EXIST."""

from __future__ import annotations

import asyncio
from collections import defaultdict
from typing import Self

from reexist.models import InvestigationBudget
from reexist.tools.http.exceptions import HttpTransportError


class RequestBudgetExhaustedError(HttpTransportError):
    """Raised when an investigation's shared outbound request budget is exhausted."""

    def __init__(
        self,
        *,
        max_requests: int,
        requests_used: int,
        component: str = "http",
    ) -> None:
        super().__init__(
            f"Investigation request budget exhausted ({requests_used}/{max_requests}) "
            f"while invoking '{component}'.",
            code="REQUEST_BUDGET_EXHAUSTED",
            status_code=None,
            retryable=False,
        )
        self.max_requests = max_requests
        self.requests_used = requests_used
        self.component = component


class RequestBudgetTracker:
    """Thread/async-safe mutable runtime request counter shared across all providers."""

    def __init__(self, max_requests: int, *, parent: RequestBudgetTracker | None = None) -> None:
        if max_requests < 0:
            raise ValueError("max_requests must be >= 0.")
        self._max_requests = max_requests
        self._parent = parent
        self._requests_used = 0
        self._lock = asyncio.Lock()
        self._component_counts: dict[str, int] = defaultdict(int)

    @classmethod
    def from_investigation_budget(cls, budget: InvestigationBudget) -> Self:
        """Create a runtime RequestBudgetTracker from an immutable InvestigationBudget."""
        return cls(max_requests=budget.max_requests)

    @property
    def max_requests(self) -> int:
        """Configured maximum number of outbound HTTP attempts."""
        return self._max_requests

    @property
    def requests_used(self) -> int:
        """Total outbound HTTP attempts consumed so far."""
        return self._requests_used

    @property
    def remaining_requests(self) -> int:
        """Remaining outbound HTTP attempts permitted."""
        remaining = max(0, self._max_requests - self._requests_used)
        return min(remaining, self._parent.remaining_requests) if self._parent else remaining

    @property
    def is_exhausted(self) -> bool:
        """Return True when no remaining request budget is available."""
        return self.remaining_requests == 0

    @property
    def usage_by_component(self) -> dict[str, int]:
        """Return a snapshot of consumed requests grouped by component name."""
        return dict(self._component_counts)

    async def consume(self, *, component: str = "http", cost: int = 1) -> int:
        """Atomically consume `cost` request units or raise RequestBudgetExhaustedError."""
        if cost < 0:
            raise ValueError("cost must be >= 0.")
        async with self._lock:
            if self._requests_used + cost > self._max_requests:
                raise RequestBudgetExhaustedError(
                    max_requests=self._max_requests,
                    requests_used=self._requests_used,
                    component=component,
                )
            if self._parent is not None:
                await self._parent.consume(component=component, cost=cost)
            self._requests_used += cost
            self._component_counts[component] += cost
            return self._requests_used
