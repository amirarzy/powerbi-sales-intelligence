"""Idempotent direct Power BI DataFrame -> local SQLite synchronization.

Source records are never deleted. Stable source IDs retain stable customer_row_id values.
No SQL Server or Sepidar connections are opened.
"""
from __future__ import annotations
import math
import sqlite3
from pathlib import Path

import matching_core as core

COLUMNS = ('CustomerHKey','CustomerH','CatH','TafzilS','CustomerS','CatS','MatchStatus')
KEYS = ('CustomerHKey','TafzilS')


def norm(value):
    if value is None:
        return None
    try:
        if math.isnan(value):
            return None
    except (TypeError, ValueError):
        pass
    s = str(value).strip()
    return None if not s or s.lower() in ('nan','none','null','<na>') else s


def norm_key(value):
    s = norm(value)
    if s is None:
        return None
    if s.endswith('.0') and s[:-2].lstrip('-').isdigit():
        s = s[:-2]
    return s


def canonicalize(data):
    r = {k: (norm_key(data[k]) if k in KEYS else norm(data[k])) for k in COLUMNS}
    if not any(r[k] for k in KEYS):
        raise ValueError('Customer row has neither Excel nor Sepidar key')
    return r


def deduplicate_exact(rows):
    seen, result = set(), []
    for row in rows:
        signature = tuple(row[c] for c in COLUMNS)
        if signature not in seen:
            seen.add(signature)
            result.append(row)
    return result, len(rows)-len(result)


def validate_unique(rows, source):
    seen_h, seen_s = {}, {}
    for pos, row in enumerate(rows, 1):
        for col, seen in (('CustomerHKey',seen_h),('TafzilS',seen_s)):
            key = row[col]
            if key is not None:
                if key in seen:
                    raise ValueError(f'{source}: conflicting repeated {col}={key} at rows {seen[key]} and {pos}')
                seen[key] = pos


def prepare_dataframe(dataset):
    missing = set(COLUMNS)-set(dataset.columns)
    if missing:
        raise ValueError(f'Missing Power BI columns: {sorted(missing)}')
    if dataset.empty:
        raise ValueError('Empty source; synchronization cancelled')
    raw = [canonicalize(dict(zip(COLUMNS, row))) for row in
           dataset.loc[:,list(COLUMNS)].itertuples(index=False,name=None)]
    cleaned, duplicates = deduplicate_exact(raw)
    validate_unique(cleaned, 'Incoming dataset')
    return cleaned, duplicates


def sync_dataframe(dataset, db_path):
    incoming, duplicates = prepare_dataframe(dataset)
    db_path = Path(db_path).resolve()
    if not db_path.is_file():
        raise FileNotFoundError(f'Database missing: {db_path}. Do not rebuild the database; check the project path.')
    conn = sqlite3.connect(db_path, timeout=45)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute('PRAGMA foreign_keys=ON')
        conn.execute('PRAGMA busy_timeout=45000')
        core.check_schema(conn)
        conn.execute('BEGIN IMMEDIATE')
        schema = {r['name'] for r in conn.execute('PRAGMA table_info(customer_join)')}
        if not {'customer_row_id',*COLUMNS,'fuzzy_scanned_at'} <= schema:
            raise RuntimeError('Unexpected customer_join schema; no changes made')
        existing = [dict(r) for r in conn.execute('SELECT * FROM customer_join')]
        prior = [canonicalize(r) for r in existing]
        validate_unique(prior, 'Existing database')
        h_map={norm_key(r['CustomerHKey']):r for r in existing if norm_key(r['CustomerHKey']) is not None}
        s_map={norm_key(r['TafzilS']):r for r in existing if norm_key(r['TafzilS']) is not None}
        inserted=updated=unchanged=0
        cols=', '.join('"'+c+'"' for c in COLUMNS)
        marks=', '.join('?' for _ in COLUMNS)
        updates=', '.join('"'+c+'"=?' for c in COLUMNS)
        for r in incoming:
            h,s=r['CustomerHKey'],r['TafzilS']
            h_existing=h_map.get(h) if h is not None else None
            s_existing=s_map.get(s) if s is not None else None
            if h_existing is not None and s_existing is not None and h_existing['customer_row_id']!=s_existing['customer_row_id']:
                raise RuntimeError(f'Existing Excel/Sepidar identities conflict: {h}, {s}; transaction cancelled')
            previous=h_existing or s_existing
            if previous is None:
                cur=conn.execute(f'INSERT INTO customer_join ({cols}) VALUES ({marks})',tuple(r[c] for c in COLUMNS))
                new={**r,'customer_row_id':cur.lastrowid}
                if h is not None: h_map[h]=new
                if s is not None: s_map[s]=new
                inserted+=1
                continue
            old_h,old_s=norm_key(previous['CustomerHKey']),norm_key(previous['TafzilS'])
            if (old_h is not None and old_h!=h) or (old_s is not None and old_s!=s):
                raise RuntimeError(f'Identity change for row {previous["customer_row_id"]}: {(old_h,old_s)} -> {(h,s)}; transaction cancelled')
            # A previously one-source row may gain its missing counterpart only if no existing row owns that counterpart.
            if any(norm_key(previous[k]) != r[k] if k in KEYS else norm(previous[k]) != r[k] for k in COLUMNS):
                cur=conn.execute(f'UPDATE customer_join SET {updates} WHERE customer_row_id=?',
                                 tuple(r[c] for c in COLUMNS)+(previous['customer_row_id'],))
                if cur.rowcount!=1:
                    raise RuntimeError('Unexpected update count')
                if h is not None: h_map[h]={**r,'customer_row_id':previous['customer_row_id']}
                if s is not None: s_map[s]={**r,'customer_row_id':previous['customer_row_id']}
                updated+=1
            else:
                unchanged+=1
        # Resolve ALL customer identities in the SAME transaction as source sync.
        # This prevents committed source rows with missing canonical IDs.
        identity_stats = core._reconcile_in_transaction(conn)
        if conn.execute('PRAGMA foreign_key_check').fetchall():
            raise RuntimeError('Foreign key validation failed')
        missing = conn.execute("""
            SELECT COUNT(*) FROM customer_join j
            LEFT JOIN customer_identity i ON i.customer_row_id = j.customer_row_id
            LEFT JOIN canonical_customer c ON c.canonical_customer_id = i.canonical_customer_id
            WHERE i.canonical_customer_id IS NULL OR c.canonical_customer_id IS NULL
        """).fetchone()[0]
        if missing:
            raise RuntimeError(f'{missing} customers lack valid canonical identities; rolling back')
        conn.commit()
        return dict(inserted=inserted, updated=updated, unchanged=unchanged,
                    exact_duplicates_ignored=duplicates, total_input=len(incoming),
                    missing_canonical=missing, **identity_stats)
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
