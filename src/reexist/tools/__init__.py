"""Shared deterministic tool interfaces and HTTP infrastructure.

Defines read-only, budget-bounded tools used by the single reasoning agent,
BEFORELIFE, and AFTERLIFE for web research, repository inspection, and evidence
retrieval.

Owner: Shared.
"""

from reexist.tools.budget import RequestBudgetExhaustedError, RequestBudgetTracker
from reexist.tools.http import (
    HttpNetworkError,
    HttpRedirectError,
    HttpResponseTooLargeError,
    HttpSecurityError,
    HttpStatusError,
    HttpTimeoutError,
    HttpTransportConfig,
    HttpTransportError,
    RetryPolicy,
    SharedHttpTransport,
)

__all__ = [
    "HttpNetworkError",
    "HttpRedirectError",
    "HttpResponseTooLargeError",
    "HttpSecurityError",
    "HttpStatusError",
    "HttpTimeoutError",
    "HttpTransportConfig",
    "HttpTransportError",
    "RequestBudgetExhaustedError",
    "RequestBudgetTracker",
    "RetryPolicy",
    "SharedHttpTransport",
]
