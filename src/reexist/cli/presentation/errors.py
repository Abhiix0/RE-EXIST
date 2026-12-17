"""Credential-safe guidance for structured failures."""

from __future__ import annotations

from rich.text import Text

from reexist.cli.presentation import text
from reexist.models import InvestigationError

_ACTIONS = {
    "GITHUB_AUTH_ERROR": "Check GITHUB_TOKEN and retry with a valid GitHub credential.",
    "GITHUB_PERMISSION_DENIED": "Check whether the configured credential can read this repository.",
    "GITHUB_NOT_FOUND": "Verify the owner/repo slug and repository access.",
    "GITHUB_RATE_LIMIT": "Wait for GitHub's rate limit to reset before retrying.",
    "GITHUB_SECONDARY_RATE_LIMIT": "Wait before retrying and reduce the pace of requests.",
    "GITHUB_NETWORK_ERROR": "Check the network connection and try again.",
    "GITHUB_TIMEOUT": "Check the connection and consider a larger --max-duration.",
    "GITHUB_INVALID_QUERY": "Review the search terms and filters with command --help.",
    "AFTERLIFE_PIPELINE_ERROR": "Check the repository slug and options, then retry.",
}


def issue_text(error: InvestigationError) -> Text:
    """Use the recorded code and controlled guidance without echoing provider payloads."""
    heading = text(f"{error.component} | {error.code}", style="error")
    action = _ACTIONS.get(error.code)
    if error.code.endswith("_BUDGET_EXHAUSTED") or error.details.get("budget_limited") == "true":
        action = "Narrow the research scope or retry with a larger --max-requests budget."
    if action:
        heading.append("\n")
        heading.append_text(text(action))
    return heading
