"""Credential redaction for report exports."""

from __future__ import annotations

import re
from urllib.parse import parse_qsl, urlsplit

from reexist.agent.reasoning import UntrustedTextSanitizer
from reexist.tools.http.security import redact_url

_HTTP_URL = re.compile(r"(https?://[^\s<>\"']+)", re.IGNORECASE)
_BASIC_AUTH = re.compile(r"(\bauthorization\s*:\s*)basic\s+[a-z0-9+/=]+", re.IGNORECASE)


def _public_url(value: str) -> str:
    """Retain public URLs while removing userinfo and sensitive query values."""
    try:
        parsed = urlsplit(value)
    except ValueError:
        return UntrustedTextSanitizer.redact_secrets(value)
    netloc = parsed.netloc.rsplit("@", 1)[-1]
    source = parsed._replace(netloc=netloc).geturl() if netloc != parsed.netloc else value
    redacted = redact_url(source)
    if parse_qsl(urlsplit(redacted).query, keep_blank_values=True) != parse_qsl(
        parsed.query, keep_blank_values=True
    ):
        return redacted
    return source


def export_text(value: str) -> str:
    """Remove recognized credentials from report text and embedded HTTP URLs."""
    value = _BASIC_AUTH.sub(r"\1[REDACTED_SECRET]", value)
    return "".join(
        _public_url(part) if index % 2 else UntrustedTextSanitizer.redact_secrets(part)
        for index, part in enumerate(_HTTP_URL.split(value))
    )
