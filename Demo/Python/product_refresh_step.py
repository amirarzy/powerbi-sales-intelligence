# Power BI: local SQLite read only; no Sepidar or product_s dependency.
from pathlib import Path
import os
import sqlite3
import pandas as pd
from contextlib import closing
path = Path(os.environ['CUSTOMER_PROJECT_ROOT']).resolve() / 'SQL' / 'product_management.db'
if not path.is_file():
    raise FileNotFoundError(str(path))
with closing(sqlite3.connect(path.as_uri() + '?mode=ro', uri=True, timeout=30)) as conn:
    result = pd.read_sql_query('SELECT ProductCode, CategoryLevel2, Brand, ProfitabilityLevel FROM product_category ORDER BY ProductCode', conn)
result['ProfitabilityLevel'] = result['ProfitabilityLevel'].astype('Int64')
