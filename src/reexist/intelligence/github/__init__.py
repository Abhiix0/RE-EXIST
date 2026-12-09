"""Read-only GitHub intelligence client package for AFTERLIFE."""

from reexist.intelligence.github.config import (
    DEFAULT_GITHUB_API_URL,
    DEFAULT_GITHUB_API_VERSION,
    GitHubConfig,
)
from reexist.intelligence.github.errors import (
    GitHubAuthenticationError,
    GitHubBudgetExhaustedError,
    GitHubClientError,
    GitHubNetworkError,
    GitHubNotFoundError,
    GitHubPermissionError,
    GitHubQueryError,
    GitHubRateLimitError,
    GitHubRedirectError,
    GitHubResponseError,
    GitHubTimeoutError,
    GitHubTransportError,
)
from reexist.intelligence.github.transport import GitHubRateLimitState, GitHubTransport

__all__ = [
    "DEFAULT_GITHUB_API_URL",
    "DEFAULT_GITHUB_API_VERSION",
    "GitHubAuthenticationError",
    "GitHubBudgetExhaustedError",
    "GitHubClientError",
    "GitHubConfig",
    "GitHubNetworkError",
    "GitHubNotFoundError",
    "GitHubPermissionError",
    "GitHubQueryError",
    "GitHubRateLimitError",
    "GitHubRateLimitState",
    "GitHubRedirectError",
    "GitHubResponseError",
    "GitHubTimeoutError",
    "GitHubTransport",
    "GitHubTransportError",
]
