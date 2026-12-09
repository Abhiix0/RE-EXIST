"""Command-line interface for RE:EXIST.

Provides the `reexist` executable entrypoint. Full command workflows
are scheduled for Phase P07.

Owner: Abhi.
Status: Foundation entrypoint only.
"""

from reexist import __version__


def main() -> int:
    """Entry point for the `reexist` CLI executable."""
    print(f"RE:EXIST v{__version__} (foundation)")
    return 0


__all__ = ["main"]

