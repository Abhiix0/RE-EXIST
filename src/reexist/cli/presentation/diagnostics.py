"""Measured provider outcomes and usage for standalone investigations."""

from __future__ import annotations

from rich.console import Console

from reexist.afterlife.investigation.models import (
    AfterlifeInvestigationOutput,
    AfterlifeProviderStatus,
)
from reexist.cli.presentation import fields, panel, table, text
from reexist.models import InvestigationBudget, SourceType

_PROVIDERS = {"github": "GitHub", "pypi": "PyPI", "osv": "OSV", "depsdev": "deps.dev"}
_OUTCOMES = {
    AfterlifeProviderStatus.QUERIED: "Queried",
    AfterlifeProviderStatus.DISABLED: "Disabled",
    AfterlifeProviderStatus.UNAVAILABLE: "Unavailable",
    AfterlifeProviderStatus.QUERY_FAILED: "Failed",
    AfterlifeProviderStatus.BUDGET_LIMITED: "Budget limited",
    AfterlifeProviderStatus.NOT_APPLICABLE: "Not applicable",
    AfterlifeProviderStatus.NO_RELEVANT_FINDINGS: "Queried, no relevant findings",
}


def render_diagnostics(
    console: Console,
    details: AfterlifeInvestigationOutput,
    limits: InvestigationBudget,
    *,
    cache_enabled: bool,
) -> None:
    """Show measured attempts and distinguish absent telemetry from zero consumption."""
    diagnostics = details.diagnostics
    if diagnostics is None:
        return
    usage = diagnostics.requests_by_provider
    status = {"github": details.discovery_provider_status}
    if details.candidate_reports:
        status.update(details.candidate_reports[0].provider_status)
    rows = table(console, "Provider", "Outcome", "Attempts / limit")
    for name, label in _PROVIDERS.items():
        outcome = status.get(name)
        cap = diagnostics.request_limits.get(name)
        measured = str(usage.get(name, 0)) if usage is not None else "Unknown"
        if outcome is not None:
            description = _OUTCOMES[outcome]
        else:
            description = "Not reached" if cap is not None else "Disabled"
        rows.add_row(text(label), text(description), text(f"{measured} / {cap or '-'}"))
    console.print(rows)

    budget = diagnostics.budget
    request_usage = (
        f"{budget.requests_used} / {limits.max_requests}"
        if budget
        else (f"Up to {limits.max_requests} configured")
    )
    values = [
        ("Requests", text(request_usage)),
        ("Duration limit", text(f"{limits.max_duration_seconds}s")),
        ("Candidate limit", text(limits.max_candidates)),
        ("deps.dev cache", text("Enabled for public graphs" if cache_enabled else "Off")),
    ]
    if budget is not None and diagnostics.response_byte_limit is not None:
        values.append(
            (
                "Response bytes",
                text(f"{budget.response_bytes:,} / {diagnostics.response_byte_limit:,}"),
            )
        )
    freshness = {
        evidence.notes
        for evidence in details.evidence
        if evidence.source_type == SourceType.DEPS_DEV and evidence.notes is not None
    }
    for note in sorted(freshness):
        values.append(("Graph freshness", text(note)))
    console.print(panel(console, fields(*values), "Investigation limits"))
