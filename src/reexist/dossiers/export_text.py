"""Credential redaction for report exports."""

from __future__ import annotations

import re
from urllib.parse import parse_qsl, urlsplit

from reexist.agent.reasoning import UntrustedTextSanitizer
from reexist.tools.http.security import redact_url

_URL = re.compile(r"([a-z][a-z0-9+.-]*://[^\s<>\"']+)", re.IGNORECASE)
_BASIC_AUTH = re.compile(r"(\bauthorization\s*:\s*)basic\s+[a-z0-9+/=]+", re.IGNORECASE)


def _public_url(value: str) -> str:
    """Retain public URLs while removing userinfo and sensitive query values."""
    try:
        parsed = urlsplit(value)
    except ValueError:
        return UntrustedTextSanitizer.redact_secrets(value)
    netloc = parsed.netloc.rsplit("@", 1)[-1]

    def mask(parameters: str) -> str:
        if "=" not in parameters:
            return parameters
        scoped = parsed._replace(netloc=netloc, query=parameters, fragment="").geturl()
        masked = urlsplit(redact_url(scoped)).query
        if parse_qsl(masked, keep_blank_values=True) == parse_qsl(
            parameters, keep_blank_values=True
        ):
            return parameters
        return masked

    updated = parsed._replace(
        netloc=netloc, query=mask(parsed.query), fragment=mask(parsed.fragment)
    )
    return updated.geturl() if updated != parsed else value


def export_text(value: str) -> str:
    """Remove recognized credentials from report text and embedded HTTP URLs."""
    value = _BASIC_AUTH.sub(r"\1[REDACTED_SECRET]", value)
    return "".join(
        _public_url(part) if index % 2 else UntrustedTextSanitizer.redact_secrets(part)
        for index, part in enumerate(_URL.split(value))
    )
