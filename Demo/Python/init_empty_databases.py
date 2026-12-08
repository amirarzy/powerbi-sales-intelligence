"""Initialize schema-only local databases in a fresh checkout; never overwrite."""
from pathlib import Path
import sqlite3
from contextlib import closing

SQL = Path(__file__).resolve().parents[1] / "SQL"

def initialize(db_name, schema_name):
    target = SQL / db_name
    # Exclusive creation: existing databases are never changed.
    with target.open("xb"):
        pass
    try:
        with closing(sqlite3.connect(target)) as conn:
            conn.executescript((SQL / schema_name).read_text(encoding="utf-8"))
            if conn.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise RuntimeError("Database integrity check failed")
    except BaseException:
        target.unlink()
        raise
    print(f"Created {target.name} (schema only)")

if __name__ == "__main__":
    specs = [("customer_resolution.db", "customer_schema.sql"),
             ("product_management.db", "product_schema.sql")]
    if any((SQL / db).exists() for db, _ in specs):
        raise FileExistsError("Existing database found; no changes made")
    for db, schema in specs:
        initialize(db, schema)
