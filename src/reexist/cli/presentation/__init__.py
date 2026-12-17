"""Shared Rich components for the RE:EXIST terminal."""

from __future__ import annotations

from typing import IO
from unicodedata import category

from rich import box
from rich.console import Console, RenderableType
from rich.panel import Panel
from rich.table import Column, Table
from rich.text import Text
from rich.theme import Theme

THEME = Theme(
    {
        "brand": "#ab96db",
        "afterlife": "#e0aa53",
        "beforelife": "#72cddd",
        "success": "green",
        "partial": "yellow",
        "error": "red",
        "muted": "#8b909d",
    }
)

_STATUS_STYLES = {
    "running": "brand",
    "in_progress": "brand",
    "completed": "success",
    "partial": "partial",
    "failed": "error",
    "cancelled": "partial",
}


def make_console(
    *, stderr: bool = False, file: IO[str] | None = None, width: int | None = None
) -> Console:
    """Build a console for the current stream and terminal capabilities."""
    return Console(
        stderr=stderr,
        file=file,
        width=width,
        theme=THEME,
        markup=False,
        emoji=False,
        highlight=False,
    )


def terminal_text(value: str) -> str:
    """Escape control and formatting characters before terminal rendering."""
    return "".join(
        f"\\u{ord(char):04x}" if category(char) in {"Cc", "Cf", "Zl", "Zp"} else char
        for char in value
    )


def text(value: object, *, style: str = "") -> Text:
    """Render a value literally with an optional trusted style."""
    return Text(terminal_text(str(value)), style=style)


def status_text(status: str) -> Text:
    """Use readable state labels with color as a secondary indicator."""
    return text(status.replace("_", " "), style=_STATUS_STYLES.get(status, "muted"))


def panel(console: Console, content: RenderableType, title: str, *, accent: str = "brand") -> Panel:
    """Frame a section with a compact left-aligned title."""
    return Panel(
        content,
        title=text(title),
        title_align="left",
        border_style=accent,
        box=box.ROUNDED if console.is_terminal else box.ASCII,
        expand=False,
    )


def table(console: Console, *headers: str) -> Table:
    """Create a compact table with consistent headers and spacing."""
    return Table(
        *(Column(header=text(header)) for header in headers),
        header_style="bold",
        border_style="muted",
        box=box.SIMPLE if console.is_terminal else box.ASCII,
        padding=(0, 1),
        highlight=False,
    )


def fields(*rows: tuple[str, RenderableType]) -> Table:
    """Lay out labelled values in a wrapping, borderless grid."""
    grid = Table.grid(padding=(0, 2))
    grid.add_column(style="muted", ratio=1)
    grid.add_column(ratio=3)
    for label, value in rows:
        grid.add_row(text(label), value)
    return grid
