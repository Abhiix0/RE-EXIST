"""CLI access for local developer preferences."""

from __future__ import annotations

import argparse

from reexist.cli.presentation import make_console, text
from reexist.cli.product import print_json
from reexist.memory import SQLiteDatabase
from reexist.memory.profile import get_profile, update_profile

_REPEATABLE = {
    "language": "languages",
    "domain": "domains",
    "interest": "interests",
    "learning-objective": "learning_objectives",
    "license": "licenses",
    "exclude-domain": "excluded_domains",
    "exclude-opportunity": "excluded_opportunities",
}


def register_profile[P: argparse.ArgumentParser](subparsers: argparse._SubParsersAction[P]) -> None:
    group = subparsers.add_parser("profile", help="Show or update local developer preferences.")
    commands = group.add_subparsers(dest="profile_command", required=True)
    show = commands.add_parser("show", help="Show saved developer preferences.")
    edit = commands.add_parser("set", help="Update provided fields, preserving other preferences.")
    for flag, destination in _REPEATABLE.items():
        edit.add_argument(f"--{flag}", dest=destination, action="append", default=argparse.SUPPRESS)
    for flag in ("experience", "budget", "complexity"):
        edit.add_argument(f"--{flag}", default=argparse.SUPPRESS)
    for flag in ("hours-per-week", "team-size"):
        edit.add_argument(f"--{flag}", type=int, default=argparse.SUPPRESS)
    edit.add_argument(
        "--clear",
        choices=(
            *_REPEATABLE.values(),
            "experience",
            "budget",
            "complexity",
            "hours_per_week",
            "team_size",
        ),
        action="append",
        default=[],
    )
    for parser in (show, edit):
        parser.add_argument(
            "--json", dest="json_output", action="store_true", default=argparse.SUPPRESS
        )


def run_profile(args: argparse.Namespace) -> int:
    db = SQLiteDatabase(args.db_path)
    try:
        db.initialize()
        if args.profile_command == "set":
            fields = (
                *_REPEATABLE.values(),
                "experience",
                "hours_per_week",
                "team_size",
                "budget",
                "complexity",
            )
            changes = {name: getattr(args, name) for name in fields if hasattr(args, name)}
            for field in args.clear:
                changes[field] = [] if field in _REPEATABLE.values() else None
            profile = update_profile(db, changes)
        else:
            profile = get_profile(db)
    finally:
        db.close()
    if args.json_output:
        print_json(profile.model_dump(mode="json"))
    else:
        console = make_console()
        for name, value in profile.model_dump().items():
            if value is not None and value != []:
                formatted = ", ".join(value) if isinstance(value, list) else value
                console.print(
                    text(name.replace("_", " ").capitalize(), style="brand"), text(formatted)
                )
    return 0
