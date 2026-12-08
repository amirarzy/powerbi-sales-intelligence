"""Local SQLite only. No Sepidar write or network connection."""
from pathlib import Path
import sqlite3
import json
from contextlib import contextmanager
import pandas as pd

FIELDS = ['CategoryLevel2', 'Brand', 'ProfitabilityLevel']
DB = Path(__file__).resolve().parents[1] / 'SQL' / 'product_management.db'

def qi(s):
    return '"' + str(s).replace('"', '""') + '"'

@contextmanager
def connect(path=DB):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(path, timeout=30)
    c.row_factory = sqlite3.Row
    try:
        yield c
        c.commit()
    except BaseException:
        c.rollback()
        raise
    finally:
        c.close()

def val(x):
    if pd.isna(x): return None
    if hasattr(x, 'item'): x = x.item()
    if isinstance(x, (str, int, float, bytes)): return x
    return str(x)

def code(x):
    if not isinstance(x, str) or not x.strip():
        raise ValueError('Product keys must be nonempty text; convert to text in Power Query before Python.')
    if x != x.strip(): raise ValueError(f"Whitespace in product key: {x!r}")
    return x

def prepare(df, key):
    df = df.copy()
    if key not in df: raise ValueError(f'Missing key {key}; columns: {list(df.columns)}')
    if len(set(map(str.casefold, df.columns))) != len(df.columns): raise ValueError('Duplicate column names')
    df[key] = df[key].map(code)
    if df[key].duplicated().any(): raise ValueError(f'Duplicate product keys: {df.loc[df[key].duplicated(False), key].head(10).tolist()}')
    return df

def schema(c, table):
    return [r['name'] for r in c.execute(f'PRAGMA table_info({qi(table)})')]

def ensure(c, table, cols, key):
    old = schema(c, table)
    if old:
        if set(old) != set(cols): raise ValueError(f'{table}: source schema changed; migration required. Existing={old}; incoming={list(cols)}')
        return
    defs = ', '.join(qi(x) + (' TEXT NOT NULL PRIMARY KEY' if x == key else '') for x in cols)
    c.execute(f'CREATE TABLE {qi(table)} ({defs})')

def insert(c, table, cols, rows, key=None):
    sql = f'INSERT INTO {qi(table)} ({", ".join(map(qi,cols))}) VALUES ({", ".join("?" for _ in cols)})'
    if key: sql += f' ON CONFLICT({qi(key)}) DO NOTHING'
    c.executemany(sql, ([val(x) for x in row] for row in rows))

def initialize(products, categories, product_key, category_key, product_name, path=DB):
    products = prepare(products, product_key)
    categories = prepare(categories, category_key)
    if product_name not in products or any(x not in categories for x in FIELDS):
        raise ValueError('Product name or editable category columns missing')
    if products.empty or categories.empty: raise ValueError('Empty source; refusing initialization')
    meta = dict(product_key=product_key, category_key=category_key, product_name=product_name, category_columns=list(categories.columns))
    with connect(path) as c:
        c.execute('BEGIN IMMEDIATE')
        c.execute('CREATE TABLE IF NOT EXISTS product_config (id INTEGER PRIMARY KEY, config TEXT NOT NULL)')
        previous = c.execute('SELECT config FROM product_config WHERE id=1').fetchone()
        if previous:
            if json.loads(previous[0]) != meta: raise ValueError('Configuration changed; migration required')
            return pd.read_sql_query('SELECT * FROM product_category', c)[list(categories.columns)]
        ensure(c, 'product_s', products.columns, product_key)
        ensure(c, 'product_category', categories.columns, category_key)
        c.execute('DELETE FROM product_s')
        insert(c, 'product_s', list(products.columns), products.itertuples(index=False, name=None))
        insert(c, 'product_category', list(categories.columns), categories.itertuples(index=False, name=None))
        actual = list(c.execute('SELECT * FROM product_category'))
        expected = [tuple(val(x) for x in row) for row in categories.itertuples(index=False, name=None)]
        if [tuple(r) for r in actual] != expected:
            raise ValueError('Initial data round-trip mismatch; rolling back')
        c.execute('INSERT INTO product_config VALUES (1, ?) ON CONFLICT(id) DO NOTHING', (json.dumps(meta),))
        return pd.read_sql_query('SELECT * FROM product_category', c)[list(categories.columns)]

def config(c):
    return json.loads(c.execute('SELECT config FROM product_config WHERE id=1').fetchone()[0])

def save_product(key, values, path=DB):
    if set(values) != set(FIELDS): raise ValueError('Only three editable fields allowed')
    with connect(path) as c:
        c.execute('BEGIN IMMEDIATE')
        m = config(c); pk, ck = m['product_key'], m['category_key']
        p = c.execute(f'SELECT * FROM product_s WHERE {qi(pk)}=?', (key,)).fetchone()
        if p is None: raise ValueError('Product no longer in current ProductS')
        values = {k: (str(v).strip() or None) if v is not None else None for k,v in values.items()}
        if values['ProfitabilityLevel'] is not None:
            values['ProfitabilityLevel'] = int(values['ProfitabilityLevel'])
        cols = m['category_columns']
        row = {x: p[x] if x in p.keys() else None for x in cols}
        row.update(values); row[ck] = key
        if m['product_name'] in cols and m['product_name'] != ck:
            row[m['product_name']] = p[m['product_name']]
        # Unknown category-only fields on NEW rows are deliberately NULL.
        sql = f'INSERT INTO product_category ({", ".join(map(qi,cols))}) VALUES ({", ".join("?" for _ in cols)}) ON CONFLICT({qi(ck)}) DO UPDATE SET ' + ', '.join(f'{qi(x)}=excluded.{qi(x)}' for x in FIELDS)
        c.execute(sql, [row[x] for x in cols])


def refresh_products(products, path=DB):
    if not Path(path).is_file(): raise FileNotFoundError('Initialize the product database first')
    with connect(path) as c:
        c.execute('BEGIN IMMEDIATE')
        m = config(c)
        products = prepare(products, m['product_key'])
        if products.empty: raise ValueError('Empty ProductS; refusing refresh')
        if m['product_name'] not in products: raise ValueError('Product name missing')
        ensure(c, 'product_s', products.columns, m['product_key'])
        c.execute('DELETE FROM product_s')
        insert(c, 'product_s', list(products.columns), products.itertuples(index=False, name=None))
        return pd.read_sql_query('SELECT * FROM product_category', c)[m['category_columns']]


# Read the imported model only; never refresh or contact Sepidar.
_POWERBI_SCRIPT = '$ErrorActionPreference = \'Stop\'\n[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)\n$ports = @()\n$roots = @(\n "$env:LOCALAPPDATA\\Microsoft\\Power BI Desktop\\AnalysisServicesWorkspaces",\n "$env:USERPROFILE\\Microsoft\\Power BI Desktop Store App\\AnalysisServicesWorkspaces"\n)\n$roots += @(Get-Item "$env:LOCALAPPDATA\\Packages\\Microsoft.MicrosoftPowerBIDesktop_*\\LocalState\\AnalysisServicesWorkspaces" -ErrorAction SilentlyContinue | ForEach-Object FullName)\nforeach ($root in $roots) {\n if (Test-Path -LiteralPath $root) {\n  foreach ($file in (Get-ChildItem -LiteralPath $root -Filter msmdsrv.port.txt -Recurse -ErrorAction SilentlyContinue)) {\n   $raw = (Get-Content -LiteralPath $file.FullName -Raw).Trim().Replace([string][char]0,\'\').Trim([char]0xFEFF).Trim()\n   if ($raw -match \'^\\d{1,5}$\') { $ports += [int]$raw }\n  }\n }\n}\n$ports = @($ports | Where-Object { $_ -gt 0 -and $_ -le 65535 } | Sort-Object -Unique)\nif (!$ports.Count) { throw \'No open Power BI Desktop model found.\' }\n# Only read imported tables. Reject DirectQuery / Dual modes conservatively via partition metadata.\nfunction Read-Table($conn, $query) {\n $cmd = $conn.CreateCommand(); $cmd.CommandText = $query; $cmd.CommandTimeout = 12\n try { $reader = $cmd.ExecuteReader(); try { $t = New-Object System.Data.DataTable; $t.Load($reader); return ,$t } finally { $reader.Dispose() } } finally { $cmd.Dispose() }\n}\n$foundModels = @(); $errors = @()\nforeach ($port in $ports) {\n $conn = New-Object System.Data.OleDb.OleDbConnection("Provider=MSOLAP;Data Source=localhost:$port;Integrated Security=SSPI;Connect Timeout=4;")\n try {\n  $conn.Open()\n  $tables = Read-Table $conn \'SELECT [ID], [Name] FROM $SYSTEM.TMSCHEMA_TABLES\'\n  $target = @($tables.Rows | Where-Object { $_.Name -ceq \'ProductS\' })\n  if ($target.Count -ne 1) { continue }\n  $tableId = [string]$target[0].ID\n  if ($tableId -notmatch \'^\\d+$\') { throw \'Unexpected table ID\' }\n  $parts = Read-Table $conn (\'SELECT [Mode] FROM $SYSTEM.TMSCHEMA_PARTITIONS WHERE [TableID] = \' + $tableId)\n  # TOM ModeType: Import=0, DirectQuery=1, Default=2, Dual=4. Default is accepted only if model default is Import.\n  $modes = @($parts.Rows | ForEach-Object { [int]$_.Mode })\n  if (!$modes.Count -or @($modes | Where-Object { $_ -notin @(0,2) }).Count) { throw \'ProductS is not confirmed Import mode; no query executed.\' }\n  if (2 -in $modes) {\n   $model = Read-Table $conn \'SELECT [DefaultMode] FROM $SYSTEM.TMSCHEMA_MODEL\'\n   if ($model.Rows.Count -ne 1 -or [int]$model.Rows[0].DefaultMode -ne 0) { throw \'Model default is not confirmed Import mode.\' }\n  }\n  $data = Read-Table $conn \'EVALUATE SELECTCOLUMNS(\'\'ProductS\'\', "ProductId", \'\'ProductS\'\'[ProductId], "Title", \'\'ProductS\'\'[Title])\'\n  $rows = @($data.Rows | ForEach-Object { [pscustomobject]@{ ProductId = [string]$_[0]; Title = $(if ($_.IsNull(1)) { $null } else { [string]$_[1] }) } })\n  if (!$rows.Count) { throw \'ProductS returned no rows.\' }\n  $foundModels += [pscustomobject]@{ port=$port; rows=$rows }\n } catch { $errors += "Port ${port}: $($_.Exception.Message)" } finally { $conn.Dispose() }\n}\nif ($foundModels.Count -ne 1) {\n if ($foundModels.Count -gt 1) { throw \'Multiple models contain ProductS. Close the other PBIX files and reopen this page.\' }\n throw (\'Could not read ProductS from an open imported model. \' + ($errors -join \'; \'))\n}\nConvertTo-Json -InputObject ($foundModels[0]) -Depth 5 -Compress\n'

def sync_from_open_powerbi(path=DB):
    import subprocess
    import base64
    encoded = base64.b64encode(_POWERBI_SCRIPT.encode("utf-16-le")).decode("ascii")
    proc = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-EncodedCommand", encoded], capture_output=True, timeout=90, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    output = proc.stdout.decode("utf-8-sig", errors="replace")
    if proc.returncode:
        raise RuntimeError(proc.stderr.decode("utf-8", errors="replace").strip() or output or "Power BI read failed")
    payload = json.loads(output)
    if not isinstance(payload, dict) or not isinstance(payload.get("rows"), list):
        raise RuntimeError(f"Unexpected Power BI JSON structure: {type(payload).__name__}")
    rows = payload["rows"]
    if not rows or any(not isinstance(r, dict) or not {"ProductId", "Title"}.issubset(r) for r in rows):
        raise RuntimeError("Invalid or empty ProductS rows; SQLite unchanged.")
    products = pd.DataFrame(rows, columns=["ProductId", "Title"])
    refresh_products(products, path=path)
    return len(products)
