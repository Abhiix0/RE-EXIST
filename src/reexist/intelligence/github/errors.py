"""Structured error hierarchy for the GitHub intelligence client."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from reexist.intelligence.github.transport import GitHubRateLimitState


class GitHubClientError(Exception):
    """Base exception for all GitHub intelligence client errors."""

    def __init__(
        self,
        message: str,
        *,
        code: str = "GITHUB_CLIENT_ERROR",
        status_code: int | None = None,
        retryable: bool = False,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.status_code = status_code
        self.retryable = retryable


class GitHubTransportError(GitHubClientError):
    """Base exception for HTTP transport failures."""


class GitHubAuthenticationError(GitHubTransportError):
    """Raised on HTTP 401 authentication failures."""

    def __init__(self, message: str = "GitHub authentication failed.") -> None:
        super().__init__(message, code="GITHUB_AUTH_ERROR", status_code=401, retryable=False)


class GitHubPermissionError(GitHubTransportError):
    """Raised on HTTP 403 permission denials unrelated to rate limits."""

    def __init__(self, message: str = "GitHub permission denied.") -> None:
        super().__init__(message, code="GITHUB_PERMISSION_DENIED", status_code=403, retryable=False)


class GitHubNotFoundError(GitHubTransportError):
    """Raised when a requested GitHub resource is not found or inaccessible."""

    def __init__(self, message: str = "GitHub resource not found or inaccessible.") -> None:
        super().__init__(message, code="GITHUB_NOT_FOUND", status_code=404, retryable=False)


class GitHubQueryError(GitHubTransportError):
    """Raised on HTTP 400/422 invalid query or validation errors."""

    def __init__(
        self,
        message: str = "GitHub rejected the request parameters.",
        *,
        status_code: int = 422,
    ) -> None:
        super().__init__(
            message,
            code="GITHUB_INVALID_QUERY",
            status_code=status_code,
            retryable=False,
        )


class GitHubRateLimitError(GitHubTransportError):
    """Raised when primary or secondary GitHub rate limits are exhausted."""

    def __init__(
        self,
        message: str = "GitHub rate limit exhausted.",
        *,
        status_code: int = 429,
        retry_after_seconds: float | None = None,
        is_secondary: bool = False,
        rate_limit_state: GitHubRateLimitState | None = None,
    ) -> None:
        super().__init__(
            message,
            code="GITHUB_SECONDARY_RATE_LIMIT" if is_secondary else "GITHUB_RATE_LIMIT",
            status_code=status_code,
            retryable=True,
        )
        self.retry_after_seconds = retry_after_seconds
        self.is_secondary = is_secondary
        self.rate_limit_state = rate_limit_state


class GitHubBudgetExhaustedError(GitHubTransportError):
    """Raised when the configured request budget is exhausted."""

    def __init__(self, budget: int) -> None:
        super().__init__(
            f"GitHub request budget exhausted ({budget} requests).",
            code="GITHUB_BUDGET_EXHAUSTED",
            status_code=None,
            retryable=False,
        )
        self.budget = budget


class GitHubTimeoutError(GitHubTransportError):
    """Raised when a GitHub HTTP request times out after bounded retries."""

    def __init__(self, message: str = "GitHub API request timed out.") -> None:
        super().__init__(message, code="GITHUB_TIMEOUT", status_code=None, retryable=True)


class GitHubNetworkError(GitHubTransportError):
    """Raised on network/protocol errors after bounded retries."""

    def __init__(self, message: str = "GitHub network request failed.") -> None:
        super().__init__(message, code="GITHUB_NETWORK_ERROR", status_code=None, retryable=True)


class GitHubRedirectError(GitHubTransportError):
    """Raised when an unsafe or cross-origin redirect or pagination URL is encountered."""

    def __init__(
        self, message: str = "Unsafe redirect or pagination destination rejected."
    ) -> None:
        super().__init__(message, code="GITHUB_UNSAFE_REDIRECT", status_code=None, retryable=False)


class GitHubResponseError(GitHubTransportError):
    """Raised on invalid, oversized, or server-error GitHub API responses."""

    def __init__(
        self,
        message: str = "Invalid or oversized GitHub API response.",
        *,
        status_code: int | None = None,
        retryable: bool = False,
    ) -> None:
        super().__init__(
            message,
            code="GITHUB_INVALID_RESPONSE",
            status_code=status_code,
            retryable=retryable,
        )
