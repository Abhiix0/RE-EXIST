"""Unit tests for Trafilatura webpage content extraction."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from pydantic import AnyHttpUrl

from reexist.tools.research import (
    ContentExtractor,
    TrafilaturaContentExtractor,
    WebPageDocument,
    sanitize_untrusted_text,
)


@pytest.mark.unit
def test_trafilatura_extracts_article_metadata_and_bounds_output() -> None:
    """TrafilaturaContentExtractor extracts text, title, author, and UTC date."""
    html = """
    <html lang="en">
      <head>
        <title>Debugging Python Packaging</title>
        <meta name="author" content="Jane Dev" />
        <meta property="article:published_time" content="2026-11-15" />
      </head>
      <body>
        <nav>Menu Home About</nav>
        <article>
          <h1>Debugging Python Packaging</h1>
          <p>Developers repeatedly lose hours to mismatched lockfiles and local Python versions
          across Windows and Linux workstations in CI pipelines.</p>
          <p>Current workarounds require manual shell scripts or heavy container wrappers.</p>
        </article>
      </body>
    </html>
    """
    doc = WebPageDocument(
        requested_url=AnyHttpUrl("https://example.com/packaging"),
        final_url=AnyHttpUrl("https://example.com/packaging"),
        status_code=200,
        content_type="text/html",
        body_text=html,
        byte_length=len(html.encode("utf-8")),
        retrieved_at=datetime(2026, 12, 10, 8, 0, tzinfo=UTC),
    )

    extractor = TrafilaturaContentExtractor(max_output_chars=5000)
    assert isinstance(extractor, ContentExtractor)
    extracted = extractor.extract(doc)

    assert extracted.source_url == doc.final_url
    assert extracted.retrieved_at == doc.retrieved_at
    assert "lockfiles" in extracted.text
    assert extracted.title == "Debugging Python Packaging"
    assert extracted.published_at == datetime(2026, 11, 15, 0, 0, tzinfo=UTC)
    assert extracted.truncated is False


@pytest.mark.unit
def test_extractor_sanitizes_control_chars_and_truncates_large_inputs() -> None:
    """Control characters are stripped and oversized inputs/outputs are bounded."""
    cleaned, trunc = sanitize_untrusted_text("Hello\x00\x07 world   \n\n\n\nNext", max_chars=10)
    assert "\x00" not in cleaned
    assert "\x07" not in cleaned
    assert trunc is True

    minimal_html = "<html><body><div>Short\x00 snippet</div></body></html>"
    doc = WebPageDocument(
        requested_url=AnyHttpUrl("https://example.com/minimal"),
        final_url=AnyHttpUrl("https://example.com/minimal"),
        status_code=200,
        content_type="text/html",
        body_text=minimal_html,
        byte_length=len(minimal_html),
    )
    extractor = TrafilaturaContentExtractor(max_input_chars=25, max_output_chars=15)
    extracted = extractor.extract(doc)
    assert extracted.truncated is True
    assert len(extracted.text) <= 15
    assert "\x00" not in extracted.text
