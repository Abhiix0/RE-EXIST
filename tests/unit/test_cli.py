"""Unit and integration tests for the `reexist` CLI."""

import json
from io import StringIO
from pathlib import Path

import httpx
import pytest
from tests.integration.test_afterlife_pipeline import _make_gh_transport

from reexist import __version__
from reexist.afterlife.discovery import RepositoryDiscoveryService
from reexist.afterlife.investigation import AfterlifePipeline
from reexist.cli import main, run_cli
from reexist.intelligence.github import GitHubClient


@pytest.mark.unit
def test_cli_help_and_version_work_without_credentials(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """`reexist` root help and --version succeed without API keys."""
    assert main([]) == 0
    out = capsys.readouterr().out
    assert "reexist" in out

    with pytest.raises(SystemExit) as exc_info:
        main(["--version"])
    assert exc_info.value.code == 0
    assert __version__ in capsys.readouterr().out


def test_cli_help_preserves_alias_and_offers_examples(capsys: pytest.CaptureFixture[str]) -> None:
    assert run_cli([]) == 0
    assert "reexist afterlife inspect pallets/click" in capsys.readouterr().out

    with pytest.raises(SystemExit) as exc:
        run_cli(["afterlife", "investigate", "--help"])
    assert exc.value.code == 0
    assert "OWNER/REPO" in capsys.readouterr().out


def test_cli_invalid_option_names_the_relevant_help(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(SystemExit) as exc:
        run_cli(["afterlife", "discover", "cli", "--intent", "bogus"])
    assert exc.value.code == 2
    output = capsys.readouterr()
    assert output.out == ""
    assert "reexist afterlife discover --help" in output.err


def test_invalid_provider_configuration_never_echoes_input(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    sample = "synthetic-credential"
    monkeypatch.setenv("GITHUB_TOKEN", sample + "\ninvalid")
    assert run_cli(["afterlife", "inspect", "org/tool", "--json"]) == 2
    output = capsys.readouterr()
    assert output.out == ""
    assert sample not in output.err
    assert "GITHUB_TOKEN" in json.loads(output.err)["error"]


def test_terminal_history_escapes_controls_without_altering_json(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from tests.fixtures import make_completed_result, make_request

    from reexist.memory import InvestigationRepository, SQLiteDatabase

    path = tmp_path / "terminal.sqlite3"
    db = SQLiteDatabase(path)
    db.initialize()
    request = make_request()
    result = make_completed_result(request_id=request.request_id)
    claim = "Observed\x1b[2J\u202e title 雪"
    result.evidence[0].claim = claim
    try:
        InvestigationRepository(db).save_result(request, result)
    finally:
        db.close()

    args = ["--db-path", str(path), "history", "evidence", result.investigation_id]
    assert run_cli(args) == 0
    rendered = capsys.readouterr().out
    assert "\x1b" not in rendered and "\u202e" not in rendered
    assert "\\u001b" in rendered and "\\u202e" in rendered
    assert result.evidence[0].evidence_id in rendered
    assert str(result.evidence[0].source_url) in rendered
    assert result.evidence[0].retrieved_at.isoformat() in rendered
    assert run_cli([*args, "--json"]) == 0
    output = capsys.readouterr()
    assert output.err == ""
    assert output.out.isascii()
    assert "\x1b" not in output.out
    assert json.loads(output.out)[0]["claim"] == claim


def test_history_delete_confirms_interactively_and_honors_yes(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from tests.fixtures import make_completed_result, make_request

    from reexist.memory import InvestigationRepository, SQLiteDatabase

    class InteractiveInput(StringIO):
        def isatty(self) -> bool:
            return True

    path = tmp_path / "confirm.sqlite3"
    db = SQLiteDatabase(path)
    db.initialize()
    request = make_request()
    result = make_completed_result(request_id=request.request_id)
    try:
        InvestigationRepository(db).save_result(request, result)
    finally:
        db.close()

    base = ["--db-path", str(path), "history"]
    delete = [*base, "delete", result.investigation_id]
    monkeypatch.setattr("sys.stdin", InteractiveInput("n\n"))
    assert run_cli(delete) == 0
    assert "Deletion cancelled" in capsys.readouterr().err
    assert run_cli([*base, "show", result.investigation_id]) == 0
    capsys.readouterr()
    assert run_cli([*delete, "--yes"]) == 0
    output = capsys.readouterr()
    assert "Deleted investigation" in output.out
    assert output.err == ""
    assert run_cli([*base, "show", result.investigation_id]) == 1


@pytest.mark.integration
def test_cli_investigate_discover_and_history_lifecycle(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Exercises investigate, history list/show/evidence/export/delete, and discover."""
    db_path = tmp_path / "cli.sqlite3"
    export_path = tmp_path / "export.json"

    def pipe_factory(_: GitHubClient) -> AfterlifePipeline:
        return AfterlifePipeline(GitHubClient(http_transport=_make_gh_transport()))

    rc = run_cli(
        [
            "--db-path",
            str(db_path),
            "afterlife",
            "inspect",
            "org/tool",
            "--json",
        ],
        pipeline_factory=pipe_factory,
    )
    assert rc == 0
    inspected = capsys.readouterr()
    assert inspected.err == ""
    assert "\x1b" not in inspected.out
    inv_payload = json.loads(inspected.out)
    inv_id = inv_payload["investigation_id"]

    # History list
    assert run_cli(["--db-path", str(db_path), "history", "list", "--json"]) == 0
    listed = json.loads(capsys.readouterr().out)
    assert listed[0]["investigation_id"] == inv_id

    # History show & evidence
    assert run_cli(["--db-path", str(db_path), "history", "show", inv_id, "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["investigation_id"] == inv_id

    assert run_cli(["--db-path", str(db_path), "history", "evidence", inv_id, "--json"]) == 0
    ev_rows = json.loads(capsys.readouterr().out)
    assert len(ev_rows) >= 1

    # Export & delete
    assert (
        run_cli(
            [
                "--db-path",
                str(db_path),
                "history",
                "export",
                inv_id,
                "--output",
                str(export_path),
            ]
        )
        == 0
    )
    assert json.loads(export_path.read_text(encoding="utf-8"))["investigation_id"] == inv_id
    capsys.readouterr()

    assert run_cli(["--db-path", str(db_path), "history", "delete", inv_id]) == 0
    capsys.readouterr()
    assert run_cli(["--db-path", str(db_path), "history", "show", inv_id]) == 1
    capsys.readouterr()

    # Discover command
    def disc_handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "total_count": 1,
                "incomplete_results": False,
                "items": [
                    {
                        "id": 42,
                        "name": "cli-tool",
                        "full_name": "org/cli-tool",
                        "owner": {"login": "org"},
                        "html_url": "https://github.com/org/cli-tool",
                        "language": "Python",
                        "default_branch": "main",
                        "created_at": "2021-01-01T00:00:00Z",
                        "updated_at": "2024-01-01T00:00:00Z",
                    }
                ],
            },
        )

    def disc_factory(_: GitHubClient) -> RepositoryDiscoveryService:
        return RepositoryDiscoveryService(
            GitHubClient(http_transport=httpx.MockTransport(disc_handler))
        )

    assert (
        run_cli(
            ["afterlife", "discover", "python cli", "--language", "Python", "--json"],
            discovery_factory=disc_factory,
        )
        == 0
    )
    discovered = capsys.readouterr()
    assert discovered.err == ""
    assert "\x1b" not in discovered.out
    disc_out = json.loads(discovered.out)
    assert disc_out["candidates"][0]["repository"]["full_name"] == "org/cli-tool"

    assert run_cli(["afterlife", "discover", "python cli"], discovery_factory=disc_factory) == 0
    rendered = capsys.readouterr().out
    assert "AFTERLIFE discovery" in rendered
    assert "org/cli-tool" in rendered
    assert "Discovery priority" in rendered
    assert "Last push: Unknown" in rendered


def test_human_inspection_renders_deterministic_findings(
    capsys: pytest.CaptureFixture[str],
) -> None:
    def factory(_: GitHubClient) -> AfterlifePipeline:
        return AfterlifePipeline(GitHubClient(http_transport=_make_gh_transport()))

    assert run_cli(["afterlife", "inspect", "org/tool", "--no-save"], pipeline_factory=factory) == 0
    output = capsys.readouterr()
    for label in (
        "org/tool",
        "Maintenance",
        "Surviving demand",
        "Preliminary strategy",
        "Feasibility",
        "Static inspection",
        "License",
        "Evidence records",
    ):
        assert label in output.out
    assert "Elapsed " in output.err


def test_history_export_and_delete_json_receipts(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from tests.fixtures import make_completed_result, make_request

    from reexist.memory import InvestigationRepository, SQLiteDatabase

    path = tmp_path / "operations.sqlite3"
    db = SQLiteDatabase(path)
    db.initialize()
    request = make_request()
    result = make_completed_result(request_id=request.request_id)
    try:
        InvestigationRepository(db).save_result(request, result)
    finally:
        db.close()

    base = ["--db-path", str(path), "--json", "history"]
    investigation_id = result.investigation_id
    for operation in ("list", "show", "evidence", "export"):
        args = [*base, operation]
        if operation != "list":
            args.append(investigation_id)
        assert run_cli(args) == 0
        output = capsys.readouterr()
        assert output.err == ""
        assert "\x1b" not in output.out
        payload = json.loads(output.out)
        row = payload[0] if isinstance(payload, list) else payload
        assert row["investigation_id"] == investigation_id

    destination = tmp_path / "saved.json"
    assert run_cli([*base, "export", investigation_id, "-o", str(destination)]) == 0
    output = capsys.readouterr()
    assert output.err == ""
    assert json.loads(output.out)["output"] == str(destination)
    saved = json.loads(destination.read_text(encoding="utf-8"))
    assert saved["investigation_id"] == investigation_id

    assert run_cli([*base, "delete", investigation_id, "--yes"]) == 0
    output = capsys.readouterr()
    assert output.err == ""
    assert json.loads(output.out) == {"investigation_id": investigation_id, "deleted": True}

    assert run_cli([*base, "show", investigation_id]) == 1
    output = capsys.readouterr()
    assert output.out == ""
    assert "not found" in output.err
