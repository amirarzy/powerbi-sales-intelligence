"""Power BI > CustomerJoin > Run Python Script.

Power BI supplies the pandas DataFrame named ``dataset``.
The script syncs customers into the existing SQLite database; source_sync.py
also reconciles canonical identities in the same transaction.
No reset or deletion is performed.
"""
from pathlib import Path
import sys
import os

PROJECT_ROOT = Path(os.environ['CUSTOMER_PROJECT_ROOT']).resolve()
PYTHON_DIR = PROJECT_ROOT / "Python"
DB_PATH = PROJECT_ROOT / "SQL" / "customer_resolution.db"

if not PYTHON_DIR.is_dir():
    raise FileNotFoundError(f"Python folder not found: {PYTHON_DIR}")
if not DB_PATH.is_file():
    raise FileNotFoundError(f"Existing SQLite database not found: {DB_PATH}")
if str(PYTHON_DIR) not in sys.path:
    sys.path.insert(0, str(PYTHON_DIR))

import matching_core as core
from source_sync import sync_dataframe

# Fail rather than silently reading one database and writing another.
if core.database_path().resolve() != DB_PATH.resolve():
    raise RuntimeError(
        f"SQLite path mismatch: matching_core={core.database_path()} ; PowerBI={DB_PATH}"
    )

summary = sync_dataframe(dataset, DB_PATH)
if summary["missing_canonical"] != 0 or summary["mapped"] != summary["source_records"]:
    raise RuntimeError(f"Incomplete canonical identity mapping: {summary}")

print("LOCAL SQLITE CUSTOMER SYNC:", summary)
result = dataset.copy()
