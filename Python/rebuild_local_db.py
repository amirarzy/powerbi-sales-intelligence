"""One-time, safe rebuild of LOCAL SQLite customer resolution database.

- No connection to SQL Server or Sepidar.
- Back up source through SQLite backup API.
- Preserve source rows, removing only fully identical duplicates.
- Reset match/canonical records as explicitly agreed.
- Explicitly close every SQLite connection before replacing the DB.
- Never delete an unsuccessful staged rebuild automatically.
"""
from __future__ import annotations

import os
import sqlite3
import uuid
from contextlib import closing
from datetime import datetime
from pathlib import Path

from source_sync import COLUMNS, canonicalize, deduplicate_exact, validate_unique

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "SQL" / "customer_resolution.db"
BACKUPS = ROOT / "SQL" / "backups"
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


def readonly(path: Path):
    return sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=10)


def check_db(path: Path, expected: int | None = None, validate_relations: bool = True):
    with closing(readonly(path)) as conn:
        integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
        if integrity != "ok":
            raise RuntimeError(f"Integrity check failed for {path}: {integrity}")
        count = conn.execute("SELECT COUNT(*) FROM customer_join").fetchone()[0]
        if expected is not None and count != expected:
            raise RuntimeError(f"Row count mismatch: {count}, expected {expected}")
        if validate_relations:
            errors = conn.execute("PRAGMA foreign_key_check").fetchall()
            if errors:
                raise RuntimeError(f"Foreign key errors in {path}: {errors[:5]}")
        return count


def backup_db(source: Path, destination: Path):
    with closing(readonly(source)) as src, closing(sqlite3.connect(destination)) as dst:
        src.backup(dst)
    # The legacy DB can contain broken foreign-key references. A backup must
    # preserve that state faithfully; referential validation belongs to the
    # newly rebuilt database, not to the historical backup.
    check_db(destination, validate_relations=False)


def main():
    if not DB.is_file():
        raise FileNotFoundError(f"Database not found: {DB}")
    BACKUPS.mkdir(parents=True, exist_ok=True)
    print("LOCAL SQLite only; Sepidar is never accessed.")
    print("Database:", DB)
    print("This one-time rebuild resets previous fuzzy proposals and manual decisions.")
    if input("Type REBUILD LOCAL to continue: ").strip() != "REBUILD LOCAL":
        print("Cancelled; no changes made.")
        return

    suffix = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    backup = BACKUPS / f"customer_resolution_before_rebuild_{suffix}.db"
    stage = DB.with_name(f"customer_resolution_stage_{suffix}_{uuid.uuid4().hex[:8]}.db")

    # Snapshot first. Read the same snapshot that will be preserved as backup.
    backup_db(DB, backup)
    print("Verified backup:", backup)

    with closing(readonly(backup)) as src:
        src.row_factory = sqlite3.Row
        raw = [canonicalize(dict(row)) for row in src.execute(
            "SELECT " + ", ".join(COLUMNS) + " FROM customer_join ORDER BY rowid"
        )]
    data, duplicates = deduplicate_exact(raw)
    validate_unique(data, "Backup source")
    print(f"Input rows: {len(raw)} | Identical duplicates skipped: {duplicates} | Unique rows: {len(data)}")

    # Stage creation: connection is closed BEFORE any OS file operation.
    try:
        with closing(sqlite3.connect(stage, timeout=10)) as dst:
            dst.execute("PRAGMA foreign_keys=ON")
            dst.executescript(SCHEMA)
            columns = ", ".join(COLUMNS)
            marks = ", ".join("?" for _ in COLUMNS)
            dst.executemany(
                f"INSERT INTO customer_join ({columns}) VALUES ({marks})",
                [tuple(row[col] for col in COLUMNS) for row in data],
            )
            dst.commit()
        check_db(stage, expected=len(data))
        with closing(readonly(stage)) as verify:
            columns = {r[1] for r in verify.execute("PRAGMA table_info(customer_join)")}
            if "customer_row_id" not in columns:
                raise RuntimeError("Missing primary key in staged database")
            for table in ("canonical_customer", "customer_identity", "match_decision"):
                if verify.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] != 0:
                    raise RuntimeError(f"Expected empty {table}")
        print("Stage validated:", stage)

        # Concurrent modifications or external locks must fail safely.
        # DB remains intact and both snapshot and stage are retained on failure.
        os.replace(stage, DB)
        print("SUCCESS: DB replaced atomically.")
        print("customer_join:", len(data))
        print("canonical_customer: 0 | customer_identity: 0 | match_decision: 0")
        print("Backup:", backup)
    except Exception as exc:
        print("REBUILD NOT COMPLETED:", exc)
        print("Original database was not deliberately modified by the failed stage.")
        print("Backup:", backup)
        print("Staged database retained if present:", stage)
        raise


if __name__ == "__main__":
    main()
