"""Structured webpage content extraction backed by Trafilatura."""

from __future__ import annotations

import html as html_lib
import re
from datetime import UTC, datetime

import trafilatura

from reexist.tools.research.contracts import (
    ExtractedContent,
    ResearchDiagnostic,
    WebPageDocument,
)

_CONTROL_CHAR_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_TAG_RE = re.compile(r"<[^>]+>")
_MULTI_SPACE_RE = re.compile(r"[ \t]+")
_MULTI_NEWLINE_RE = re.compile(r"\n{3,}")


def sanitize_untrusted_text(text: str, *, max_chars: int = 50_000) -> tuple[str, bool]:
    """Strip control characters, normalize whitespace, and bound length."""
    cleaned = _CONTROL_CHAR_RE.sub("", text)
    cleaned = _MULTI_SPACE_RE.sub(" ", cleaned)
    cleaned = _MULTI_NEWLINE_RE.sub("\n\n", cleaned).strip()
    if len(cleaned) > max_chars:
        return cleaned[:max_chars].rstrip(), True
    return cleaned, False


def _parse_published_date(raw_date: str | None) -> datetime | None:
    if not raw_date:
        return None
    cleaned = raw_date.strip()
    if not cleaned:
        return None
    try:
        parsed = datetime.fromisoformat(cleaned.replace("Z", "+00:00"))
        return parsed if parsed.tzinfo is not None else parsed.replace(tzinfo=UTC)
    except ValueError:
        pass
    for fmt in ("%Y-%m-%d", "%Y/%m/%d"):
        try:
            return datetime.strptime(cleaned[:10], fmt).replace(tzinfo=UTC)
        except ValueError:
            continue
    return None


def _fallback_html_text(raw_html: str) -> str:
    stripped = re.sub(r"(?is)<(script|style).*?>.*?</\1>", " ", raw_html)
    stripped = _TAG_RE.sub(" ", stripped)
    return html_lib.unescape(stripped)


class TrafilaturaContentExtractor:
    """Bounded, untrusted-data-safe content extractor using Trafilatura."""

    def __init__(
        self,
        *,
        max_input_chars: int = 300_000,
        max_output_chars: int = 50_000,
    ) -> None:
        self._max_input_chars = max_input_chars
        self._max_output_chars = max_output_chars

    def extract(self, document: WebPageDocument) -> ExtractedContent:
        """Extract normalized text, title, author, and timestamps from a webpage."""
        diagnostics: list[ResearchDiagnostic] = []
        raw_html = document.body_text
        input_truncated = document.truncated
        if len(raw_html) > self._max_input_chars:
            raw_html = raw_html[: self._max_input_chars]
            input_truncated = True
            diagnostics.append(
                ResearchDiagnostic(
                    provider_name="trafilatura",
                    stage="extract",
                    message=f"Input HTML truncated to {self._max_input_chars} characters.",
                    url=document.final_url,
                )
            )

        if document.content_type == "text/plain":
            cleaned_text, out_truncated = sanitize_untrusted_text(
                raw_html, max_chars=self._max_output_chars
            )
            return ExtractedContent(
                source_url=document.final_url,
                retrieved_at=document.retrieved_at,
                text=cleaned_text,
                extractor="plain_text",
                truncated=input_truncated or out_truncated,
                diagnostics=diagnostics,
            )

        extracted_text = trafilatura.extract(
            raw_html,
            url=str(document.final_url),
            include_comments=False,
            include_tables=True,
            favor_precision=True,
        )
        metadata = trafilatura.extract_metadata(raw_html, default_url=str(document.final_url))

        extractor_name = "trafilatura"
        if not extracted_text:
            extracted_text = _fallback_html_text(raw_html)
            extractor_name = "trafilatura_fallback"
            diagnostics.append(
                ResearchDiagnostic(
                    provider_name="trafilatura",
                    stage="extract",
                    message=(
                        "Trafilatura returned empty main text; used bounded tag-strip fallback."
                    ),
                    url=document.final_url,
                )
            )

        cleaned_text, out_truncated = sanitize_untrusted_text(
            extracted_text, max_chars=self._max_output_chars
        )

        title: str | None = None
        author: str | None = None
        published_at: datetime | None = None
        language: str | None = None
        if metadata is not None:
            if metadata.title:
                title, _ = sanitize_untrusted_text(str(metadata.title), max_chars=500)
            if metadata.author:
                author, _ = sanitize_untrusted_text(str(metadata.author), max_chars=200)
            if metadata.date:
                published_at = _parse_published_date(str(metadata.date))
                if published_at is None:
                    diagnostics.append(
                        ResearchDiagnostic(
                            provider_name="trafilatura",
                            stage="extract",
                            message=f"Unparseable publication date ignored: {metadata.date}",
                            url=document.final_url,
                        )
                    )
            if getattr(metadata, "language", None):
                language = str(metadata.language)[:20]

        return ExtractedContent(
            source_url=document.final_url,
            title=title or None,
            author=author or None,
            published_at=published_at,
            retrieved_at=document.retrieved_at,
            text=cleaned_text,
            language=language,
            extractor=extractor_name,
            truncated=input_truncated or out_truncated,
            diagnostics=diagnostics,
        )
