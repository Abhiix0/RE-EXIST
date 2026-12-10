"""Consolidated AFTERLIFE lifecycle checks across CLI, persistence and restart."""

from __future__ import annotations

import json
from functools import partial

import pytest
from tests.integration.test_afterlife_pipeline import _make_gh_transport

from reexist.afterlife.investigation import open_investigation_pipeline
from reexist.cli import commands
from reexist.cli.app import run_cli
from reexist.intelligence.github import GitHubConfig
from reexist.memory import InvestigationRepository, SQLiteDatabase


@pytest.mark.integration
def test_completed_investigation_survives_restart_with_evidence_and_export(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], tmp_path
) -> None:
    """A completed run and its evidence remain readable after the database is reopened."""

    def transport(provider: str):
        assert provider == "github"
        return _make_gh_transport()

    monkeypatch.setattr(
        commands,
        "open_investigation_pipeline",
        partial(open_investigation_pipeline, transport_factory=transport),
    )
    db_path = tmp_path / "lifecycle.sqlite3"
    connection = ["--db-path", str(db_path)]
    optional = [
        "--disable-provider=pypi",
        "--disable-provider=osv",
        "--disable-provider=depsdev",
    ]

    assert (
        run_cli(
            [*connection, "afterlife", "investigate", "org/tool", "--json", *optional],
            github_config=GitHubConfig(),
        )
        == 0
    )
    result = json.loads(capsys.readouterr().out)
    investigation_id = result["investigation_id"]
    evidence_ids = {record["evidence_id"] for record in result["evidence"]}
    assert result["status"] == "completed"
    assert evidence_ids
    assert result["verdict"] is not None
    assert result["verdict_rationale"]
    assert "Preliminary" in result["verdict_rationale"]

    # Each CLI call opens and closes its own connection, so this exercises restart.
    assert run_cli([*connection, "history", "show", investigation_id, "--json"]) == 0
    reloaded = json.loads(capsys.readouterr().out)
    assert reloaded["investigation_id"] == investigation_id
    assert {record["evidence_id"] for record in reloaded["evidence"]} == evidence_ids

    assert run_cli([*connection, "history", "evidence", investigation_id, "--json"]) == 0
    evidence = json.loads(capsys.readouterr().out)
    assert {record["evidence_id"] for record in evidence} == evidence_ids
    assert all(record["investigation_id"] == investigation_id for record in evidence)

    assert run_cli([*connection, "history", "export", investigation_id]) == 0
    exported = json.loads(capsys.readouterr().out)
    assert exported["investigation_id"] == investigation_id
    assert {record["evidence_id"] for record in exported["evidence"]} == evidence_ids

    # Verify the SQLite layer directly after all CLI connections are closed.
    db = SQLiteDatabase(db_path)
    db.initialize()
    try:
        stored = InvestigationRepository(db).get_result(investigation_id)
        assert stored is not None
        assert stored.investigation_id == investigation_id
        assert {record.evidence_id for record in stored.evidence} == evidence_ids
    finally:
        db.close()
