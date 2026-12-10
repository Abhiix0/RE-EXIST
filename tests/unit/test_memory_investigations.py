"""Unit tests for SQLite investigation and evidence persistence."""

from pathlib import Path

import pytest
from tests.fixtures import make_completed_result, make_partial_result, make_request

from reexist.memory import (
    EvidenceRepository,
    FeedbackRecord,
    InvestigationRepository,
    SQLiteDatabase,
)
from reexist.models import InvestigationMode, InvestigationStatus, SourceMetadata


@pytest.mark.unit
def test_investigation_repository_crud_and_cascade_delete(tmp_path: Path) -> None:
    """Saves partial and completed results, lists, stores feedback, and cascades deletes."""
    db = SQLiteDatabase(tmp_path / "test.sqlite3")
    db.initialize()
    try:
        repo = InvestigationRepository(db)
        ev_repo = EvidenceRepository(db)

        req = make_request(mode=InvestigationMode.AFTERLIFE)
        partial = make_partial_result(investigation_id="inv-1", request_id=req.request_id)
        repo.save_result(req, partial)

        loaded_partial = repo.get_result("inv-1")
        assert loaded_partial is not None
        assert loaded_partial.status == InvestigationStatus.PARTIAL

        completed = make_completed_result(
            mode=InvestigationMode.AFTERLIFE,
            investigation_id="inv-1",
            request_id=req.request_id,
        )
        observation = completed.evidence[0]
        observation.metadata = SourceMetadata(
            source_url=observation.source_url,
            source_type=observation.source_type,
            retrieved_at=observation.retrieved_at,
            platform_item_id="fixture-observation",
        )
        observation.is_contradictory = True
        repo.save_result(req, completed)
        loaded_completed = repo.get_result("inv-1")
        assert loaded_completed is not None
        assert loaded_completed.status == InvestigationStatus.COMPLETED

        summaries = repo.list_investigations(mode=InvestigationMode.AFTERLIFE)
        assert len(summaries) == 1
        assert summaries[0].investigation_id == "inv-1"

        persisted_ev = ev_repo.list_by_investigation("inv-1")
        assert len(persisted_ev) == 1
        assert persisted_ev[0] == loaded_completed.evidence[0]
        assert persisted_ev[0].metadata == observation.metadata
        assert persisted_ev[0].is_contradictory
        assert persisted_ev[0].investigation_id == "inv-1"

        repo.save_feedback(
            FeedbackRecord(investigation_id="inv-1", rating=5, comment="Accurate verdict.")
        )
        assert len(repo.list_feedback("inv-1")) == 1

        assert repo.delete_investigation("inv-1") is True
        assert repo.get_result("inv-1") is None
        assert ev_repo.list_by_investigation("inv-1") == []
    finally:
        db.close()
