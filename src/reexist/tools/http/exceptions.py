"""Structured exceptions for the shared asynchronous HTTP transport."""

from __future__ import annotations


class HttpTransportError(Exception):
    """Base exception for generic shared HTTP transport failures."""

    def __init__(
        self,
        message: str,
        *,
        code: str = "HTTP_TRANSPORT_ERROR",
        status_code: int | None = None,
        retryable: bool = False,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.status_code = status_code
        self.retryable = retryable


class HttpTimeoutError(HttpTransportError):
    """Raised when an HTTP request times out after bounded retries."""

    def __init__(self, message: str = "HTTP request timed out.") -> None:
        super().__init__(message, code="HTTP_TIMEOUT", status_code=None, retryable=True)


class HttpNetworkError(HttpTransportError):
    """Raised when a network or protocol failure persists after bounded retries."""

    def __init__(self, message: str = "HTTP network request failed.") -> None:
        super().__init__(message, code="HTTP_NETWORK_ERROR", status_code=None, retryable=True)


class HttpStatusError(HttpTransportError):
    """Raised on non-2xx HTTP status responses after applicable retries."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int,
        retryable: bool = False,
        retry_after_seconds: float | None = None,
    ) -> None:
        super().__init__(
            message,
            code="HTTP_STATUS_ERROR",
            status_code=status_code,
            retryable=retryable,
        )
        self.retry_after_seconds = retry_after_seconds


class HttpRedirectError(HttpTransportError):
    """Raised when a redirect is disallowed or exceeds maximum redirect hops."""

    def __init__(
        self,
        message: str = "HTTP redirect rejected.",
        *,
        status_code: int | None = None,
    ) -> None:
        super().__init__(
            message,
            code="HTTP_REDIRECT_REJECTED",
            status_code=status_code,
            retryable=False,
        )


class HttpResponseTooLargeError(HttpTransportError):
    """Raised when a response exceeds the configured byte limit."""

    def __init__(
        self,
        message: str = "HTTP response exceeded maximum allowed size.",
        *,
        status_code: int | None = None,
    ) -> None:
        super().__init__(
            message,
            code="HTTP_RESPONSE_TOO_LARGE",
            status_code=status_code,
            retryable=False,
        )


class HttpSecurityError(HttpTransportError):
    """Raised when a request violates URL or header safety constraints."""

    def __init__(self, message: str = "HTTP request violated security policy.") -> None:
        super().__init__(message, code="HTTP_SECURITY_ERROR", status_code=None, retryable=False)
