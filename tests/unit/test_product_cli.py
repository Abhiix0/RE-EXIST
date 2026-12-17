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


def test_afterlife_agent_uses_shared_path_without_inference(monkeypatch, capsys) -> None:
    class Runtime:
        async def investigate(self, request, *, persist):
            assert request.mode is InvestigationMode.AFTERLIFE
            assert request.target_repository == "org/tool"
            assert request.budget.allow_paid_providers is False
            return InvestigationResult.model_validate(
                {
                    "request_id": request.request_id,
                    "mode": request.mode,
                    "status": "partial",
                    "summary": "Repository permissions are uncertain.",
                    "partial_info": {"is_partial": True},
                }
            )

    monkeypatch.setattr("reexist.cli.product.make_runtime", lambda *args: Runtime())
    assert run_cli(["afterlife", "inspect", "org/tool", "--agent", "--no-save", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["mode"] == "afterlife"


def test_compare_reads_original_objective_and_preserves_json(tmp_path, monkeypatch, capsys) -> None:
    from reexist.memory import InvestigationRepository, SQLiteDatabase
    from reexist.models import InvestigationRequest

    path = tmp_path / "local.sqlite3"
    database = SQLiteDatabase(path)
    database.initialize()
    original = InvestigationRequest(
        mode="afterlife", objective="Verify tool parity", target_repository="org/tool"
    )
    result = InvestigationResult.model_validate(
        {
            "request_id": original.request_id,
            "mode": original.mode,
            "status": "partial",
            "summary": "An original investigation.",
            "partial_info": {"is_partial": True},
        }
    )
    InvestigationRepository(database).save_result(original, result)
    database.close()

    class Runtime:
        async def investigate(self, request, *, persist):
            assert not persist
            assert request.mode is InvestigationMode.COMPARE
            assert request.objective == original.objective
            assert request.target_repository == original.target_repository
            return result.model_copy(update={"mode": request.mode})

    monkeypatch.setattr("reexist.cli.product.make_runtime", lambda *args: Runtime())
    assert (
        run_cli(["--db-path", str(path), "compare", result.investigation_id, "--no-save", "--json"])
        == 0
    )
    assert json.loads(capsys.readouterr().out)["mode"] == "compare"


def test_dossier_exports_saved_record_as_json_and_markdown(tmp_path, capsys) -> None:
    from reexist.memory import InvestigationRepository, SQLiteDatabase
    from reexist.models import InvestigationRequest

    path = tmp_path / "dossier.sqlite3"
    database = SQLiteDatabase(path)
    database.initialize()
    original = InvestigationRequest(mode="beforelife", objective="Verify tool parity")
    result = InvestigationResult.model_validate(
        {
            "request_id": original.request_id,
            "mode": original.mode,
            "status": "partial",
            "summary": "There is limited evidence.",
            "partial_info": {"is_partial": True},
        }
    )
    InvestigationRepository(database).save_result(original, result)
    database.close()
    command = ["--db-path", str(path), "dossier", "export", result.investigation_id]
    assert run_cli([*command, "--format", "json"]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["objective"] == original.objective
    assert run_cli([*command, "--format", "markdown"]) == 0
    assert "There is limited evidence." in capsys.readouterr().out


def test_profile_edit_preserves_history_independent_preferences(tmp_path, capsys) -> None:
    base = ["--db-path", str(tmp_path / "profiles.db"), "--json", "profile"]
    assert run_cli([*base, "set", "--language", "Python", "--hours-per-week", "4"]) == 0
    assert json.loads(capsys.readouterr().out)["hours_per_week"] == 4
    assert run_cli([*base, "set", "--interest", "Developer tooling"]) == 0
    capsys.readouterr()
    assert run_cli([*base, "show"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["languages"] == ["Python"]
    assert data["interests"] == ["Developer tooling"]


def test_feedback_is_explicit_and_keeps_saved_result_unchanged(tmp_path, capsys) -> None:
    from reexist.memory import InvestigationRepository, SQLiteDatabase
    from reexist.models import InvestigationRequest

    path = tmp_path / "feedback.sqlite3"
    database = SQLiteDatabase(path)
    database.initialize()
    request = InvestigationRequest(mode="beforelife", objective="Research feedback")
    result = InvestigationResult.model_validate(
        {
            "request_id": request.request_id,
            "mode": request.mode,
            "status": "partial",
            "summary": "Several open questions remain.",
            "partial_info": {"is_partial": True},
        }
    )
    repository = InvestigationRepository(database)
    repository.save_result(request, result)
    database.close()
    command = ["--db-path", str(path), "--json", "feedback", result.investigation_id]
    assert run_cli([*command, "--comment", "Try a smaller scope.", "--rating", "3"]) == 0
    capsys.readouterr()
    assert run_cli([*command, "--list"]) == 0
    feedback = json.loads(capsys.readouterr().out)
    assert feedback[0]["comment"] == "Try a smaller scope."
    assert feedback[0]["rating"] == 3
    assert repository.get_result(result.investigation_id) == result
    database.close()


def test_config_reports_credential_presence_without_values(monkeypatch, capsys) -> None:
    monkeypatch.setenv("GITHUB_TOKEN", "test-private-session-token")
    monkeypatch.setenv("REEXIST_LLM_PROVIDER", "groq")
    monkeypatch.setenv("REEXIST_LLM_MODEL", "fixture-model")
    monkeypatch.setenv("REEXIST_LLM_API_KEY", "test-private-model-credential")
    assert run_cli(["config", "--json"]) == 0
    out = capsys.readouterr().out
    assert "test-private" not in out
    config = json.loads(out)
    assert config["providers"]["github_rest"] == "credential present"
    assert config["inference"]["provider"] == "groq"
    assert "credential present" in config["inference"]["status"]


def test_public_cli_command_help_and_configuration_json(tmp_path, monkeypatch) -> None:
    import os
    import subprocess
    import sys
    from pathlib import Path

    monkeypatch.setenv("NO_COLOR", "1")
    monkeypatch.setenv("COLUMNS", "46")
    monkeypatch.delenv("REEXIST_LLM_PROVIDER", raising=False)
    monkeypatch.delenv("REEXIST_LLM_MODEL", raising=False)
    monkeypatch.delenv("REEXIST_LLM_API_KEY", raising=False)
    monkeypatch.delenv("REEXIST_LLM_BASE_URL", raising=False)

    entrypoint = Path(sys.executable).with_name("reexist.exe" if os.name == "nt" else "reexist")

    def cli(*args):
        return subprocess.run(
            [str(entrypoint), *args],
            cwd=tmp_path,
            capture_output=True,
            timeout=20,
            check=True,
            text=True,
            env=os.environ.copy(),
        )

    help_result = cli("--help")
    for command in (
        "beforelife",
        "afterlife",
        "compare",
        "explore",
        "dossier",
        "profile",
        "feedback",
    ):
        assert command in help_result.stdout
    diagnostics = cli("config", "--json")
    assert "\x1b" not in diagnostics.stdout
    assert json.loads(diagnostics.stdout)["inference"]["status"] == "deterministic mode"


def test_product_cli_persists_bounded_linked_run_with_mock_providers(
    tmp_path, monkeypatch, capsys
) -> None:
    import httpx

    from reexist.intelligence.github import GitHubConfig
    from reexist.runtime import InvestigationRuntime

    paths: list[str] = []

    def response(request: httpx.Request) -> httpx.Response:
        paths.append(request.url.path)
        return httpx.Response(404, json={"message": "Not Found"})

    def runtime(args, github, database):
        return InvestigationRuntime(
            database=database,
            github=GitHubConfig(max_retries=0),
            web_search=False,
            transports=lambda provider: httpx.MockTransport(response),
        )

    monkeypatch.setattr("reexist.cli.product.make_runtime", runtime)
    base = ["--db-path", str(tmp_path / "lifecycle.sqlite3"), "--json"]
    assert (
        run_cli(
            [
                *base,
                "explore",
                "Check the original problem",
                "--repository",
                "org/tool",
                "--max-requests",
                "1",
                "--no-web-search",
            ]
        )
        == 0
    )
    result = json.loads(capsys.readouterr().out)
    assert result["partial_info"]["budget_exhausted"]
    assert paths == ["/repos/org/tool"]
    assert run_cli([*base, "dossier", "show", result["investigation_id"]]) == 0
    dossier = json.loads(capsys.readouterr().out)
    assert dossier["comparison"]["coverage"] == "incomplete"
    assert len(dossier["comparison"]["strategies"]) == 9
    assert paths == ["/repos/org/tool"]
