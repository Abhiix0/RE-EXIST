"""Typed SQLite repositories for investigations, evidence, and feedback."""

from __future__ import annotations

import json
import sqlite3
from uuid import uuid4

from pydantic import AwareDatetime, Field

from reexist.memory.database import SQLiteDatabase
from reexist.models import (
    EvidenceRecord,
    InvestigationMode,
    InvestigationRequest,
    InvestigationResult,
    InvestigationStatus,
    ReexistBaseModel,
    utc_now,
)


class StoredInvestigationSummary(ReexistBaseModel):
    """Lightweight summary row for listing persisted investigations."""

    investigation_id: str
    request_id: str
    mode: InvestigationMode
    status: InvestigationStatus
    target_repository: str | None = None
    objective: str
    created_at: AwareDatetime
    updated_at: AwareDatetime


class FeedbackRecord(ReexistBaseModel):
    """User feedback attached to a persisted investigation."""

    feedback_id: str = Field(default_factory=lambda: str(uuid4()))
    investigation_id: str = Field(min_length=1)
    rating: int | None = Field(default=None, ge=1, le=5)
    comment: str = Field(min_length=1, max_length=2000)
    created_at: AwareDatetime = Field(default_factory=utc_now)


class EvidenceRepository:
    """Stores and retrieves source-traceable EvidenceRecords with FK integrity."""

    def __init__(self, db: SQLiteDatabase) -> None:
        self._db = db

    def save_many(self, investigation_id: str, records: list[EvidenceRecord]) -> None:
        """Persist evidence records for an existing investigation inside a transaction."""
        with self._db.transaction() as conn:
            self._upsert_in_conn(conn, investigation_id, records)

    def _upsert_in_conn(
        self,
        conn: sqlite3.Connection,
        investigation_id: str,
        records: list[EvidenceRecord],
    ) -> None:
        for rec in records:
            conn.execute(
                """
                INSERT INTO evidence_records (
                    evidence_id, investigation_id, source_url, source_type,
                    retrieved_at, published_at, claim, extract,
                    epistemic_status, reliability, notes, metadata_json, is_contradictory
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(investigation_id, evidence_id) DO UPDATE SET
                    source_url = excluded.source_url,
                    source_type = excluded.source_type,
                    retrieved_at = excluded.retrieved_at,
                    published_at = excluded.published_at,
                    claim = excluded.claim,
                    extract = excluded.extract,
                    epistemic_status = excluded.epistemic_status,
                    reliability = excluded.reliability,
                    notes = excluded.notes,
                    metadata_json = excluded.metadata_json,
                    is_contradictory = excluded.is_contradictory
                """,
                (
                    rec.evidence_id,
                    investigation_id,
                    str(rec.source_url),
                    rec.source_type.value,
                    rec.retrieved_at.isoformat(),
                    rec.published_at.isoformat() if rec.published_at else None,
                    rec.claim,
                    rec.extract,
                    rec.epistemic_status.value,
                    rec.reliability.value,
                    rec.notes,
                    rec.metadata.model_dump_json() if rec.metadata else None,
                    rec.is_contradictory,
                ),
            )

    def list_by_investigation(self, investigation_id: str) -> list[EvidenceRecord]:
        """Return all persisted EvidenceRecords for an investigation."""
        conn = self._db.connect()
        rows = conn.execute(
            """
            SELECT evidence_id, investigation_id, source_url, source_type,
                   retrieved_at, published_at, claim, extract,
                   epistemic_status, reliability, notes, metadata_json, is_contradictory
            FROM evidence_records
            WHERE investigation_id = ?
            ORDER BY retrieved_at ASC, evidence_id ASC
            """,
            (investigation_id,),
        ).fetchall()
        records: list[EvidenceRecord] = []
        for row in rows:
            values = dict(row)
            metadata_json = values.pop("metadata_json")
            if metadata_json is not None:
                values["metadata"] = json.loads(metadata_json)
            records.append(EvidenceRecord.model_validate(values))
        return records


class InvestigationRepository:
    """Transactional persistence for InvestigationRequest, InvestigationResult, and feedback."""

    def __init__(self, db: SQLiteDatabase) -> None:
        self._db = db
        self._evidence = EvidenceRepository(db)

    def create_pending(
        self,
        request: InvestigationRequest,
        *,
        investigation_id: str | None = None,
    ) -> str:
        """Persist a newly created pending investigation record."""
        inv_id = investigation_id or str(uuid4())
        now_iso = utc_now().isoformat()
        with self._db.transaction() as conn:
            conn.execute(
                """
                INSERT INTO investigations (
                    investigation_id, request_id, mode, status,
                    target_repository, objective, request_json,
                    result_json, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, NULL, ?, ?)
                """,
                (
                    inv_id,
                    request.request_id,
                    request.mode.value,
                    InvestigationStatus.PENDING.value,
                    request.target_repository,
                    request.objective,
                    request.model_dump_json(),
                    now_iso,
                    now_iso,
                ),
            )
        return inv_id

    def save_result(
        self,
        request: InvestigationRequest,
        result: InvestigationResult,
        *,
        details_json: str | None = None,
    ) -> None:
        """Atomically persist or update an InvestigationResult (partial or completed) + evidence."""
        now_iso = utc_now().isoformat()
        records = [
            record
            if record.investigation_id == result.investigation_id
            else record.model_copy(update={"investigation_id": result.investigation_id})
            for record in result.evidence
        ]
        stored_result = result.model_copy(update={"evidence": records})
        with self._db.transaction() as conn:
            conn.execute(
                """
                INSERT INTO investigations (
                    investigation_id, request_id, mode, status,
                    target_repository, objective, request_json,
                    result_json, created_at, updated_at, details_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(investigation_id) DO UPDATE SET
                    mode = excluded.mode,
                    status = excluded.status,
                    result_json = excluded.result_json,
                    details_json = COALESCE(excluded.details_json, investigations.details_json),
                    updated_at = excluded.updated_at
                """,
                (
                    result.investigation_id,
                    request.request_id,
                    result.mode.value,
                    result.status.value,
                    request.target_repository,
                    request.objective,
                    request.model_dump_json(),
                    stored_result.model_dump_json(),
                    result.started_at.isoformat(),
                    now_iso,
                    details_json,
                ),
            )
            self._evidence._upsert_in_conn(conn, result.investigation_id, records)

    def get_details_json(self, investigation_id: str) -> str | None:
        """Retrieve optional foundation details from the same investigation record."""
        row = (
            self._db.connect()
            .execute(
                "SELECT details_json FROM investigations WHERE investigation_id = ?",
                (investigation_id,),
            )
            .fetchone()
        )
        return str(row["details_json"]) if row and row["details_json"] is not None else None

    def get_result(self, investigation_id: str) -> InvestigationResult | None:
        """Retrieve a persisted InvestigationResult by ID, or None if not found."""
        conn = self._db.connect()
        row = conn.execute(
            "SELECT result_json FROM investigations WHERE investigation_id = ?",
            (investigation_id,),
        ).fetchone()
        if row is None or row["result_json"] is None:
            return None
        return InvestigationResult.model_validate_json(row["result_json"])

    def get_saved(
        self, investigation_id: str
    ) -> tuple[InvestigationRequest, InvestigationResult, str | None] | None:
        """Read the original request, result and optional details in one snapshot."""
        row = (
            self._db.connect()
            .execute(
                "SELECT request_json, result_json, details_json FROM investigations "
                "WHERE investigation_id = ?",
                (investigation_id,),
            )
            .fetchone()
        )
        if row is None or row["result_json"] is None:
            return None
        return (
            InvestigationRequest.model_validate_json(row["request_json"]),
            InvestigationResult.model_validate_json(row["result_json"]),
            row["details_json"],
        )

    def list_investigations(
        self,
        *,
        mode: InvestigationMode | None = None,
        status: InvestigationStatus | None = None,
        limit: int = 50,
    ) -> list[StoredInvestigationSummary]:
        """List persisted investigations with optional mode and status filters."""
        clauses: list[str] = []
        params: list[object] = []
        if mode is not None:
            clauses.append("mode = ?")
            params.append(mode.value)
        if status is not None:
            clauses.append("status = ?")
            params.append(status.value)

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        params.append(max(1, limit))

        conn = self._db.connect()
        rows = conn.execute(
            f"""
            SELECT investigation_id, request_id, mode, status,
                   target_repository, objective, created_at, updated_at
            FROM investigations
            {where_sql}
            ORDER BY updated_at DESC
            LIMIT ?
            """,
            tuple(params),
        ).fetchall()
        return [StoredInvestigationSummary.model_validate(dict(row)) for row in rows]

    def delete_investigation(self, investigation_id: str) -> bool:
        """Delete an investigation and cascade-delete its evidence and feedback."""
        with self._db.transaction() as conn:
            cursor = conn.execute(
                "DELETE FROM investigations WHERE investigation_id = ?",
                (investigation_id,),
            )
            return cursor.rowcount > 0

    def save_feedback(self, feedback: FeedbackRecord) -> None:
        """Persist explicit user feedback for an investigation."""
        with self._db.transaction() as conn:
            conn.execute(
                """
                INSERT INTO feedback (feedback_id, investigation_id, rating, comment, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    feedback.feedback_id,
                    feedback.investigation_id,
                    feedback.rating,
                    feedback.comment,
                    feedback.created_at.isoformat(),
                ),
            )

    def list_feedback(self, investigation_id: str) -> list[FeedbackRecord]:
        """Return all feedback entries for an investigation."""
        conn = self._db.connect()
        rows = conn.execute(
            """
            SELECT feedback_id, investigation_id, rating, comment, created_at
            FROM feedback
            WHERE investigation_id = ?
            ORDER BY created_at ASC
            """,
            (investigation_id,),
        ).fetchall()
        return [FeedbackRecord.model_validate(dict(row)) for row in rows]
