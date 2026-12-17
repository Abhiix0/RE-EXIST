"""Present and export dossiers regenerated from local investigation history."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from rich.markdown import Markdown

from reexist.cli.presentation import make_console, text
from reexist.dossiers import render_json, render_markdown
from reexist.dossiers.saved import load_dossier
from reexist.memory import InvestigationRepository, SQLiteDatabase


def register_dossier[P: argparse.ArgumentParser](subparsers: argparse._SubParsersAction[P]) -> None:
    group = subparsers.add_parser("dossier", help="Show or export saved opportunity dossiers.")
    commands = group.add_subparsers(dest="dossier_command", required=True)
    show = commands.add_parser("show", help="Show a saved opportunity dossier.")
    show.add_argument("investigation_id")
    show.add_argument("--json", dest="json_output", action="store_true", default=argparse.SUPPRESS)
    export = commands.add_parser("export", help="Export a saved opportunity dossier.")
    export.add_argument("investigation_id")
    export.add_argument("--format", choices=("markdown", "json"), default="markdown")
    export.add_argument("--output", "-o", type=Path)


def run_dossier(args: argparse.Namespace) -> int:
    db = SQLiteDatabase(args.db_path)
    try:
        db.initialize()
        dossier = load_dossier(InvestigationRepository(db), args.investigation_id)
    finally:
        db.close()
    if dossier is None:
        make_console(stderr=True).print(
            text("Investigation not found. See history list.", style="error")
        )
        return 1

    json_output = args.json_output or getattr(args, "format", None) == "json"
    output = render_json(dossier) if json_output else render_markdown(dossier)
    if args.dossier_command == "show" and not json_output:
        make_console().print(Markdown(output, hyperlinks=False))
    elif path := getattr(args, "output", None):
        path.write_text(output, encoding="utf-8")
    else:
        sys.stdout.write(output)
    return 0
