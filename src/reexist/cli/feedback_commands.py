"""Record and retrieve explicit local opportunity feedback."""

from __future__ import annotations

import argparse

from reexist.cli.presentation import make_console, text
from reexist.cli.product import print_json
from reexist.memory import FeedbackRecord, InvestigationRepository, SQLiteDatabase


def register_feedback[P: argparse.ArgumentParser](
    subparsers: argparse._SubParsersAction[P],
) -> None:
    command = subparsers.add_parser(
        "feedback", help="Record or list feedback for an investigation."
    )
    command.add_argument("investigation_id")
    action = command.add_mutually_exclusive_group(required=True)
    action.add_argument("--comment", help="Record a feedback comment locally.")
    action.add_argument("--list", action="store_true", help="List previously recorded feedback.")
    command.add_argument(
        "--rating", type=int, choices=range(1, 6), help="Optional rating from 1 to 5."
    )
    command.add_argument(
        "--json", dest="json_output", action="store_true", default=argparse.SUPPRESS
    )


def run_feedback(args: argparse.Namespace) -> int:
    database = SQLiteDatabase(args.db_path)
    try:
        database.initialize()
        repository = InvestigationRepository(database)
        if repository.get_result(args.investigation_id) is None:
            make_console(stderr=True).print(
                text("Investigation not found. See history list.", style="error")
            )
            return 1
        if args.list:
            if args.rating is not None:
                raise ValueError("Rating applies when recording a comment.")
            records = repository.list_feedback(args.investigation_id)
        else:
            feedback = FeedbackRecord(
                investigation_id=args.investigation_id, comment=args.comment, rating=args.rating
            )
            repository.save_feedback(feedback)
            records = [feedback]
    finally:
        database.close()
    if args.json_output:
        print_json([item.model_dump(mode="json") for item in records])
    else:
        console = make_console()
        for item in records:
            rating = f" · {item.rating}/5" if item.rating is not None else ""
            console.print(
                text(f"{item.created_at.date()}{rating}", style="muted"), text(item.comment)
            )
        if not records:
            console.print(text("No feedback recorded.", style="muted"))
    return 0
