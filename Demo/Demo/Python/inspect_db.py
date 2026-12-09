"""Reset ONLY the local customer SQLite database to an EMPTY fresh schema.

All historical decisions/canonical assignments will be reset deliberately.
The existing DB is backed up (SQLite API) before any replacement.
Then Power BI sync must repopulate customers from CURRENT Excel/Sepidar.
No SQL Server connection and no Excel write occurs here.
"""
from __future__ import annotations
import os
import sqlite3
from pathlib import Path
from datetime import datetime
from contextlib import closing
from uuid import uuid4

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB = PROJECT_ROOT / "SQL" / "customer_resolution.db"
BACKUP_DIR = PROJECT_ROOT / "SQL" / "backups"

SCHEMA = """
PRAGMA foreign_keys=ON;
CREATE TABLE customer_join (
 customer_row_id INTEGER PRIMARY KEY,
 CustomerHKey TEXT, CustomerH TEXT, CatH TEXT,
 TafzilS TEXT, CustomerS TEXT, CatS TEXT, MatchStatus TEXT,
 fuzzy_scanned_at TEXT
);
CREATE UNIQUE INDEX ux_customer_h ON customer_join(CustomerHKey) WHERE CustomerHKey IS NOT NULL;
CREATE UNIQUE INDEX ux_customer_s ON customer_join(TafzilS) WHERE TafzilS IS NOT NULL;
CREATE TABLE canonical_customer (
 canonical_customer_id INTEGER PRIMARY KEY,
 canonical_name TEXT, final_category TEXT,
 name_status TEXT NOT NULL DEFAULT 'Auto' CHECK(name_status IN ('Auto','Manual','NeedsReview')),
 category_status TEXT NOT NULL DEFAULT 'Auto' CHECK(category_status IN ('Auto','Manual','NeedsReview')),
 created_at TEXT DEFAULT CURRENT_TIMESTAMP, updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE customer_identity (
 customer_row_id INTEGER PRIMARY KEY REFERENCES customer_join(customer_row_id) ON DELETE RESTRICT,
 canonical_customer_id INTEGER NOT NULL REFERENCES canonical_customer(canonical_customer_id) ON DELETE RESTRICT,
 assigned_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_identity_canon ON customer_identity(canonical_customer_id);
CREATE TABLE match_decision (
 decision_id INTEGER PRIMARY KEY,
 source_row_id INTEGER NOT NULL REFERENCES customer_join(customer_row_id) ON DELETE RESTRICT,
 candidate_row_id INTEGER NOT NULL REFERENCES customer_join(customer_row_id) ON DELETE RESTRICT,
 fuzzy_score REAL NOT NULL CHECK(fuzzy_score BETWEEN 0 AND 100),
 decision TEXT NOT NULL DEFAULT 'Unresolved' CHECK(decision IN ('Unresolved','Approved','Rejected')),
 algorithm_version TEXT, selected_name TEXT, selected_category TEXT,
 created_at TEXT DEFAULT CURRENT_TIMESTAMP, decided_at TEXT,
 CHECK(source_row_id < candidate_row_id),
 UNIQUE(source_row_id,candidate_row_id)
);
CREATE INDEX idx_decision_status_score ON match_decision(decision,fuzzy_score);
"""


def verify(path, empty=True):
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as c:
        if c.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise RuntimeError(f"SQLite integrity_check failed: {path}")
        if empty:
            for t in ("customer_join", "canonical_customer", "customer_identity", "match_decision"):
                if c.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0]:
                    raise RuntimeError(f"Fresh database is not empty: {t}")
            if c.execute("PRAGMA foreign_key_check").fetchall():
                raise RuntimeError("Foreign key validation failed")


def main():
    if not DB.is_file():
        raise FileNotFoundError(f"Existing local SQLite DB not found: {DB}")
    print("Project root:", PROJECT_ROOT)
    print("Database:", DB)
    print("This will RESET ALL old matches, manual names, and canonical IDs.")
    print("It does not edit Excel or Sepidar. You MUST refresh Power BI afterward.")
    if input("Type RESET ALL MATCHES to confirm: ").strip() != "RESET ALL MATCHES":
        print("Cancelled, no changes made.")
        return
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    backup = BACKUP_DIR / f"customer_resolution_FULL_BACKUP_{stamp}.db"
    stage = DB.with_name(f"customer_resolution_NEW_{stamp}_{uuid4().hex[:6]}.db")
    try:
        # Online backup is internally consistent even if the current database has WAL files.
        with closing(sqlite3.connect(DB.resolve().as_uri() + "?mode=ro", uri=True, timeout=15)) as src:
            with closing(sqlite3.connect(backup)) as dst:
                src.backup(dst)
        verify(backup, empty=False)
        print("Verified full backup:", backup)
        with closing(sqlite3.connect(stage)) as fresh:
            fresh.executescript(SCHEMA)
            fresh.commit()
        verify(stage)
        # Avoid silently replacing a DB with sidecar WAL: close Power BI/Streamlit first.
        if DB.with_name(DB.name + "-wal").exists() or DB.with_name(DB.name + "-shm").exists():
            raise RuntimeError("SQLite WAL/SHM sidecar files exist. Close all applications; do not delete these files. No replacement done.")
        os.replace(stage, DB)
        print("SUCCESS: Local customer database is EMPTY and ready for source sync")
        print("Backed up old data:", backup)
        print("NEXT: Open Power BI and refresh the query that calls source_sync.sync_dataframe")
        print("THEN: Start Streamlit to calculate NEW match proposals")
    except Exception:
        print("Stopped. Backup location (if created):", backup)
        print("Staged database location (if created):", stage)
        raise

if __name__ == "__main__":
    main()
