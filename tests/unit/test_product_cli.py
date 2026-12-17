import json

import pytest

from reexist.cli.app import run_cli
from reexist.models import InvestigationMode, InvestigationResult


@pytest.mark.parametrize("command", ["discover", "inspect"])
def test_beforelife_command_runs_investigation_with_clean_json(
    command, monkeypatch, capsys
) -> None:
    class Runtime:
        async def investigate(self, request, *, persist):
            assert not persist
            assert request.mode is InvestigationMode.BEFORELIFE
            assert request.budget.max_requests == 4
            return InvestigationResult.model_validate(
                {
                    "request_id": request.request_id,
                    "mode": request.mode,
                    "status": "partial",
                    "summary": "Problem discovery produced limited evidence.",
                    "partial_info": {"is_partial": True},
                }
            )

    monkeypatch.setattr("reexist.cli.product.make_runtime", lambda *args: Runtime())
    assert (
        run_cli(
            [
                "--json",
                "beforelife",
                command,
                "Python tools",
                "--max-requests",
                "4",
                "--no-save",
            ]
        )
        == 0
    )
    captured = capsys.readouterr()
    document = json.loads(captured.out)
    assert document["mode"] == "beforelife"
    assert document["status"] == "partial"
    assert not captured.err
