from __future__ import annotations

from io import BytesIO, StringIO, TextIOWrapper

import pytest

from reexist.cli.presentation import make_console, panel, status_text, table, text


def test_presentation_renders_literal_text_and_named_styles() -> None:
    stream = StringIO()
    console = make_console(file=stream, width=48)
    rows = table(console, "State", "Observation")
    rows.add_row(status_text("partial"), text("[bold]literal[/bold]"))
    console.print(panel(console, rows, "AFTERLIFE", accent="afterlife"))

    output = stream.getvalue()
    assert "partial" in output
    assert "[bold]literal[/bold]" in output
    assert "AFTERLIFE" in output
    assert "\x1b" not in output


def test_progress_reports_observed_stage_states_with_plain_diagnostics() -> None:
    from reexist.afterlife.investigation.models import AfterlifeProgressEvent, AfterlifeStageState
    from reexist.cli.presentation.progress import InvestigationProgress
    from reexist.models import InvestigationStatus

    stream = StringIO()
    progress = InvestigationProgress(make_console(file=stream, width=80))
    with progress.display():
        for stage, state in (
            ("discovery", AfterlifeStageState.RUNNING),
            ("discovery", AfterlifeStageState.PARTIAL),
            ("history_and_dormancy", AfterlifeStageState.RUNNING),
        ):
            progress.record(
                AfterlifeProgressEvent(
                    investigation_id="lookup", stage=stage, message=stage, state=state
                )
            )
        progress.finish(InvestigationStatus.CANCELLED)
    output = stream.getvalue()
    assert "Repository discovery | partial" in output
    assert "History and maintenance | cancelled" in output
    assert "Static inspection | skipped" in output
    assert "Elapsed " in output
    assert "Requests" not in output
    assert "\x1b" not in output


def test_redirected_ascii_output_is_literal_at_narrow_width(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("FORCE_COLOR", "1")
    raw = BytesIO()
    with TextIOWrapper(raw, encoding="ascii", errors="strict", write_through=True) as stream:
        console = make_console(file=stream, width=32)
        console.print(panel(console, text("雪\x1b]8;;url\x07\u009b\u202e\ud800"), "[title]"))
        output = raw.getvalue().decode("ascii")
    assert "\x1b" not in output
    assert "\x07" not in output
    compact = "".join(output.splitlines()).replace(" ", "").replace("|", "")
    for escaped in (r"\u96ea", r"\u001b", r"\u0007", r"\u009b", r"\u202e", r"\ud800"):
        assert escaped in compact
    assert "[title]" in output
    assert all(len(line) <= 32 for line in output.splitlines() if "|" not in line)


def test_no_color_disables_terminal_styles(monkeypatch: pytest.MonkeyPatch) -> None:
    class TerminalOutput(StringIO):
        def isatty(self) -> bool:
            return True

    monkeypatch.setenv("NO_COLOR", "")
    stream = TerminalOutput()
    console = make_console(file=stream, width=50)
    console.print(text("[red]content", style="bold error"))
    assert stream.getvalue() == "[red]content\n"
