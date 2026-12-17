"""Display AFTERLIFE stage transitions on the diagnostic stream."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from time import monotonic

from rich.console import Console, Group
from rich.live import Live
from rich.text import Text

from reexist.afterlife.investigation.models import AfterlifeProgressEvent, AfterlifeStageState
from reexist.cli.presentation import fields, panel, status_text, text
from reexist.models import InvestigationStatus

_STAGE_LABELS = {
    "discovery": "Repository discovery",
    "history_and_dormancy": "History and maintenance",
    "archaeology": "Static inspection",
    "demand": "Surviving demand",
    "dependencies_and_security": "Dependencies, security and license",
    "recovery": "Recovery assessment",
}


class InvestigationProgress:
    """Render the stages reported by one standalone inspection."""

    def __init__(self, console: Console) -> None:
        self.console = console
        self.states = dict.fromkeys(_STAGE_LABELS, AfterlifeStageState.PENDING)
        self.last_event: AfterlifeProgressEvent | None = None
        self.started_at = monotonic()
        self.live: Live | None = None

    def _render(self) -> Group:
        stages = fields(
            *((label, status_text(self.states[stage])) for stage, label in _STAGE_LABELS.items())
        )
        return Group(stages, self._elapsed())

    def _elapsed(self) -> Text:
        detail = f"Elapsed {monotonic() - self.started_at:.1f}s"
        if self.last_event is not None and self.last_event.budget is not None:
            budget = self.last_event.budget
            detail += f" | Requests {budget.requests_used}/{budget.max_requests}"
        return text(detail, style="muted")

    @contextmanager
    def display(self) -> Iterator[None]:
        """Refresh in place on interactive terminals and log transitions elsewhere."""
        if not self.console.is_terminal or self.console.is_dumb_terminal or self.console.no_color:
            yield
            return
        with Live(
            get_renderable=lambda: panel(
                self.console, self._render(), "AFTERLIFE inspection", accent="afterlife"
            ),
            console=self.console,
            redirect_stdout=False,
            redirect_stderr=False,
            transient=True,
        ) as live:
            self.live = live
            try:
                yield
            finally:
                self.live = None

    def record(self, event: AfterlifeProgressEvent) -> None:
        """Record a reported state and its optional measured budget."""
        if event.stage == "providers":
            if self.live is None:
                self.console.print(text(event.message, style="muted"))
            return
        self.last_event = event
        self._set_state(event.stage, event.state)

    def _set_state(self, stage: str, state: AfterlifeStageState) -> None:
        self.states[stage] = state
        if self.live is not None:
            self.live.refresh()
        elif state not in {AfterlifeStageState.PENDING, AfterlifeStageState.RUNNING}:
            detail = text(f"{_STAGE_LABELS.get(stage, stage)} | ")
            detail.append_text(status_text(state.value))
            self.console.print(detail)

    def finish(self, status: InvestigationStatus) -> None:
        """Close pending rows after the outcome is known."""
        for stage, state in self.states.items():
            if state == AfterlifeStageState.PENDING:
                self._set_state(stage, AfterlifeStageState.SKIPPED)
            elif state == AfterlifeStageState.RUNNING:
                if status == InvestigationStatus.CANCELLED:
                    self._set_state(stage, AfterlifeStageState.CANCELLED)
                else:
                    self._set_state(stage, AfterlifeStageState.FAILED)
        if self.live is None:
            self.console.print(self._elapsed())
