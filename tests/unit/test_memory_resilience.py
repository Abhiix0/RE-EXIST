"""Resilience and lifecycle tests for local SQLite storage."""

import sqlite3
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from tests.fixtures import make_completed_result, make_evidence_record, make_request

from reexist.memory import (
    EvidenceRepository,
    FeedbackRecord,
    InvestigationRepository,
    ProviderCache,
    SQLiteDatabase,
)
from reexist.models import InvestigationMode


@pytest.mark.unit
def test_transaction_rollback_and_fk_enforcement(tmp_path: Path) -> None:
    """Failed transactions roll back cleanly and FK constraints reject orphan evidence."""
    db = SQLiteDatabase(tmp_path / "resilience.sqlite3")
    db.initialize()
    try:
        repo = InvestigationRepository(db)
        ev_repo = EvidenceRepository(db)
        req = make_request(mode=InvestigationMode.AFTERLIFE)

        with pytest.raises(RuntimeError), db.transaction():
            repo.create_pending(req, investigation_id="inv-rollback")
            raise RuntimeError("Simulated crash mid-transaction")

        # Note: create_pending uses its own transaction; test direct conn rollback:
        with pytest.raises(RuntimeError), db.transaction() as conn:
            conn.execute(
                """
                INSERT INTO investigations (
                    investigation_id, request_id, mode, status,
                    target_repository, objective, request_json,
                    result_json, created_at, updated_at
                ) VALUES ('inv-atomic', 'r1', 'afterlife', 'pending',
                          NULL, 'obj', '{}', NULL, '2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z')
                """
            )
            raise RuntimeError("Abort atomic block")

        assert repo.get_result("inv-atomic") is None
        assert repo.list_investigations() == [] or all(
            s.investigation_id != "inv-atomic" for s in repo.list_investigations()
        )

        # Orphan evidence rejected by foreign key constraint
        with pytest.raises(sqlite3.IntegrityError):
            ev_repo.save_many("nonexistent-inv", [make_evidence_record()])
    finally:
        db.close()


@pytest.mark.unit
def test_restart_persistence_and_corrupted_cache_handling(tmp_path: Path) -> None:
    """Data survives close/reopen; corrupted cache JSON returns None safely."""
    db_path = tmp_path / "restart.sqlite3"
    db1 = SQLiteDatabase(db_path)
    db1.initialize()
    req = make_request(mode=InvestigationMode.AFTERLIFE)
    res = make_completed_result(
        mode=InvestigationMode.AFTERLIFE,
        investigation_id="inv-persist",
        request_id=req.request_id,
    )
    InvestigationRepository(db1).save_result(req, res)
    InvestigationRepository(db1).save_feedback(
        FeedbackRecord(investigation_id="inv-persist", rating=4, comment="Saved across restart")
    )
    cache1 = ProviderCache(db1)
    key = cache1.put("github", "org/repo", {"ok": True})
    db1.close()

    # Corrupt cache payload JSON in DB
    db2 = SQLiteDatabase(db_path)
    db2.initialize()
    try:
        loaded = InvestigationRepository(db2).get_result("inv-persist")
        assert loaded is not None
        assert loaded.investigation_id == "inv-persist"
        assert len(InvestigationRepository(db2).list_feedback("inv-persist")) == 1

        with db2.transaction() as conn:
            conn.execute(
                "UPDATE provider_cache SET payload_json = '{corrupt' WHERE cache_key = ?",
                (key,),
            )
        assert ProviderCache(db2).get("github", "org/repo", allow_stale=True) is None
    finally:
        db2.close()


@pytest.mark.unit
def test_concurrent_cache_writes_succeed_under_wal(tmp_path: Path) -> None:
    """Concurrent threaded cache writes complete without database lock failures."""
    db = SQLiteDatabase(tmp_path / "concurrent.sqlite3")
    db.initialize()
    try:
        cache = ProviderCache(db, max_entries=100)

        def write_item(idx: int) -> str:
            return cache.put("pypi", f"pkg-{idx}", {"idx": idx})

        with ThreadPoolExecutor(max_workers=4) as pool:
            keys = list(pool.map(write_item, range(12)))
        assert len(keys) == 12
    finally:
        db.close()
