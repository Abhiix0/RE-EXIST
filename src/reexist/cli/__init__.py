"""Command-line interface for RE:EXIST.

Provides the `reexist` executable entrypoint supporting AFTERLIFE discovery,
repository investigation, and local SQLite history management.

Owner: Abhi.
"""

from reexist.cli.app import build_parser, main, run_cli

__all__ = ["build_parser", "main", "run_cli"]
