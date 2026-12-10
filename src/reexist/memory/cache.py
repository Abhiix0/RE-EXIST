"""Bounded, credential-safe SQLite research provider cache."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timedelta
from typing import Any

from pydantic import AwareDatetime

from reexist.memory.database import SQLiteDatabase
from reexist.models import ReexistBaseModel, utc_now

_FORBIDDEN_CREDENTIAL_MARKERS = ("authorization", "bearer ", "ghp_", "github_pat_")


class CacheLookupResult(ReexistBaseModel):
    """Typed cache entry metadata preserving freshness vs staleness."""

    cache_key: str
    provider: str
    resource_key: str
    payload: Any
    etag: str | None = None
    created_at: AwareDatetime
    expires_at: AwareDatetime
    is_stale: bool


class ProviderCache:
    """Bounded local SQLite cache for read-only provider responses."""

    def __init__(
        self,
        db: SQLiteDatabase,
        *,
        max_entries: int = 500,
    ) -> None:
        self._db = db
        self._max_entries = max(1, max_entries)

    @staticmethod
    def build_key(provider: str, resource_key: str) -> str:
        """Compute a deterministic SHA-256 cache key."""
        raw = f"{provider.strip().lower()}::{resource_key.strip()}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def put(
        self,
        provider: str,
        resource_key: str,
        payload: Any,
        *,
        ttl_seconds: int = 3600,
        etag: str | None = None,
        now: datetime | None = None,
    ) -> str:
        """Store a JSON-serializable payload while rejecting credential-like content."""
        serialized = json.dumps(payload, separators=(",", ":"), sort_keys=True)
        stored_text = (serialized + (etag or "")).lower()
        if any(marker in stored_text for marker in _FORBIDDEN_CREDENTIAL_MARKERS):
            raise ValueError("Refusing to cache payload containing credential/auth markers.")

        ts = now or utc_now()
        expires = ts + timedelta(seconds=max(1, ttl_seconds))
        key = self.build_key(provider, resource_key)

        with self._db.transaction() as conn:
            conn.execute(
                """
                INSERT INTO provider_cache (
                    cache_key, provider, resource_key, payload_json, etag, created_at, expires_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(cache_key) DO UPDATE SET
                    payload_json = excluded.payload_json,
                    etag = excluded.etag,
                    created_at = excluded.created_at,
                    expires_at = excluded.expires_at
                """,
                (
                    key,
                    provider.strip().lower(),
                    resource_key.strip(),
                    serialized,
                    etag,
                    ts.isoformat(),
                    expires.isoformat(),
                ),
            )
            conn.execute(
                """
                DELETE FROM provider_cache
                WHERE cache_key IN (
                    SELECT cache_key FROM provider_cache
                    ORDER BY created_at DESC
                    LIMIT -1 OFFSET ?
                )
                """,
                (self._max_entries,),
            )
        return key

    def revalidate(
        self,
        entry: CacheLookupResult,
        *,
        ttl_seconds: int,
        now: datetime | None = None,
    ) -> None:
        """Extend freshness after a conditional response without rewriting retrieval time."""
        expires = (now or utc_now()) + timedelta(seconds=max(1, ttl_seconds))
        with self._db.transaction() as conn:
            conn.execute(
                """
                UPDATE provider_cache SET expires_at = ?
                WHERE cache_key = ? AND created_at = ? AND etag = ?
                """,
                (expires.isoformat(), entry.cache_key, entry.created_at.isoformat(), entry.etag),
            )

    def get(
        self,
        provider: str,
        resource_key: str,
        *,
        allow_stale: bool = False,
        now: datetime | None = None,
    ) -> CacheLookupResult | None:
        """Retrieve a cached entry, keeping stale entries explicitly flagged."""
        key = self.build_key(provider, resource_key)
        conn = self._db.connect()
        row = conn.execute(
            """
            SELECT cache_key, provider, resource_key, payload_json, etag, created_at, expires_at
            FROM provider_cache
            WHERE cache_key = ?
            """,
            (key,),
        ).fetchone()
        if row is None:
            return None

        ts = now or utc_now()
        try:
            expires_at = datetime.fromisoformat(row["expires_at"])
            created_at = datetime.fromisoformat(row["created_at"])
            is_stale = ts >= expires_at
            payload = json.loads(row["payload_json"])
        except (TypeError, ValueError):
            return None
        if is_stale and not allow_stale:
            return None

        return CacheLookupResult(
            cache_key=row["cache_key"],
            provider=row["provider"],
            resource_key=row["resource_key"],
            payload=payload,
            etag=row["etag"],
            created_at=created_at,
            expires_at=expires_at,
            is_stale=is_stale,
        )

    def invalidate(self, provider: str, resource_key: str) -> bool:
        """Delete a single cache entry."""
        key = self.build_key(provider, resource_key)
        with self._db.transaction() as conn:
            cur = conn.execute("DELETE FROM provider_cache WHERE cache_key = ?", (key,))
            return cur.rowcount > 0

    def purge_expired(self, *, now: datetime | None = None) -> int:
        """Remove all expired cache entries and return the count deleted."""
        ts = (now or utc_now()).isoformat()
        with self._db.transaction() as conn:
            cur = conn.execute("DELETE FROM provider_cache WHERE expires_at < ?", (ts,))
            return cur.rowcount
