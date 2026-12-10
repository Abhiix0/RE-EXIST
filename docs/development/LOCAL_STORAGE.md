# Local Persistence & Research Caching (`reexist.memory`)

RE:EXIST stores investigation history, evidence records, user feedback, and bounded provider cache entries locally in SQLite (`data/reexist.sqlite3` by default, excluded from version control via `.gitignore`).

## Privacy & Security Guarantees

- **Local-first**: No data is sent to cloud databases.
- **No cached credentials**: `ProviderCache` rejects payloads containing authentication or token markers (`authorization`, `bearer `, `ghp_`, `github_pat_`).
- **Staleness transparency**: Expired cache entries are never returned by default and are explicitly flagged `is_stale=True` when `allow_stale=True` is requested.
- **User control**: Users can inspect, export (JSON), and delete (`delete_investigation`, which cascades to evidence and feedback) any stored investigation.
- **Schema migrations**: `SQLiteDatabase.initialize()` applies versioned migrations tracked in `schema_migrations` rather than overwriting existing databases.

Schema version 2 adds evidence source metadata and contradiction markers. Investigation results and the evidence listing round-trip these fields. Saved CLI runs optionally cache validated public deps.dev dependency graphs. The default freshness period is one hour. The runtime accepts an alternate TTL, and conditional revalidation preserves the original retrieval timestamp. The cache retains expired entries briefly for revalidation and bounds the total entry count.

The research cache stores no authenticated GitHub responses. `--no-cache` bypasses research caching while retaining investigation storage. `--no-save` avoids opening SQLite during the investigation.

