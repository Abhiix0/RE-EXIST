from __future__ import annotations

from io import StringIO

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
