"""Local investigation history views."""

from __future__ import annotations

from collections.abc import Sequence

from rich.console import Console

from reexist.cli.presentation import fields, panel, status_text, table, text
from reexist.memory.repositories import StoredInvestigationSummary
from reexist.models import EvidenceRecord


def render_history(console: Console, rows: Sequence[StoredInvestigationSummary]) -> None:
    """List saved investigations with their targets and last update."""
    if not rows:
        console.print(text("No persisted investigations found.", style="muted"))
        return
    if console.width < 100:
        for row in rows:
            console.print(text(row.investigation_id, style="brand"))
            console.print(
                fields(
                    ("Mode", text(row.mode.value)),
                    ("Status", status_text(row.status.value)),
                    ("Repository", text(row.target_repository or "Unknown")),
                    ("Objective", text(row.objective)),
                    ("Updated", text(row.updated_at.isoformat())),
                )
            )
        return

    results = table(
        console, "Investigation ID", "Mode", "Status", "Repository", "Objective", "Updated"
    )
    for row in rows:
        results.add_row(
            text(row.investigation_id),
            text(row.mode.value),
            status_text(row.status.value),
            text(row.target_repository or "Unknown"),
            text(row.objective),
            text(row.updated_at.isoformat()),
        )
    console.print(results)


def render_evidence(console: Console, records: Sequence[EvidenceRecord]) -> None:
    """Show traceable evidence claims, sources and collection times."""
    if not records:
        console.print(text("No evidence records found.", style="muted"))
        return
    for record in records:
        rows = fields(
            ("Evidence ID", text(record.evidence_id)),
            ("Claim", text(record.claim)),
            ("Source", text(record.source_url)),
            ("Type", text(record.source_type.value)),
            ("Retrieved", text(record.retrieved_at.isoformat())),
            ("Epistemic status", text(record.epistemic_status.value)),
            ("Reliability", text(record.reliability.value)),
        )
        console.print(panel(console, rows, "Evidence record"))
