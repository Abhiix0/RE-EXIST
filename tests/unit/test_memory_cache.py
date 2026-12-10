"""Unit tests for bounded SQLite research provider caching."""

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from reexist.memory import ProviderCache, SQLiteDatabase


@pytest.mark.unit
def test_provider_cache_ttl_staleness_eviction_and_credential_rejection(tmp_path: Path) -> None:
    """Cache enforces TTL, flags stale entries, bounds size, and rejects credentials."""
    db = SQLiteDatabase(tmp_path / "cache.sqlite3")
    db.initialize()
    try:
        cache = ProviderCache(db, max_entries=2)
        t0 = datetime(2026, 12, 10, 10, 0, tzinfo=UTC)

        with pytest.raises(ValueError):
            cache.put("github", "org/repo", {"authorization": "Bearer secret"}, now=t0)

        cache.put("github", "org/one", {"stars": 1}, ttl_seconds=60, etag='W/"1"', now=t0)
        fresh = cache.get("github", "org/one", now=t0 + timedelta(seconds=30))
        assert fresh is not None
        assert fresh.is_stale is False
        assert fresh.etag == 'W/"1"'

        expired_hidden = cache.get("github", "org/one", now=t0 + timedelta(seconds=120))
        assert expired_hidden is None

        stale_allowed = cache.get(
            "github",
            "org/one",
            allow_stale=True,
            now=t0 + timedelta(seconds=120),
        )
        assert stale_allowed is not None
        assert stale_allowed.is_stale is True

        # Max entries eviction
        cache.put("github", "org/two", {"stars": 2}, now=t0 + timedelta(seconds=1))
        cache.put("github", "org/three", {"stars": 3}, now=t0 + timedelta(seconds=2))
        assert cache.get("github", "org/one", allow_stale=True, now=t0) is None
        assert cache.purge_expired(now=t0 + timedelta(seconds=5000)) == 2
    finally:
        db.close()
