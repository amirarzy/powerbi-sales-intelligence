
"""Incremental, local-only customer resolution for SQLite.

No connection to Sepidar. Never truncates customer_identity or
canonical_customer.

All source rows, including Unresolved/Rejected/no proposal, receive
an identity.

Manual-choice conflicts during merges are rejected transactionally
instead of silently clearing user selections.
"""

from __future__ import annotations

import sqlite3
from collections import defaultdict
from contextlib import closing
from datetime import datetime
from pathlib import Path


DB_NAME = "customer_resolution.db"
ALGO = "token-gram-rapidfuzz-v1"


def database_path():
    here = Path(__file__).resolve().parent

    paths = (
        here.parent / "SQL" / DB_NAME,
        here / "SQL" / DB_NAME,
    )

    for path in paths:
        if path.is_file():
            return path

    raise FileNotFoundError(
        "Local DB not found: " + ", ".join(map(str, paths))
    )


def connect(readonly=False):
    path = database_path()

    if readonly:
        conn = sqlite3.connect(
            path.resolve().as_uri() + "?mode=ro",
            uri=True,
            timeout=20,
        )
    else:
        conn = sqlite3.connect(path, timeout=20)

    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA busy_timeout=20000")

    return conn


def backup(conn, label):
    folder = database_path().parent / "backups"
    folder.mkdir(exist_ok=True)

    target = folder / (
        f"{label}_{datetime.now():%Y%m%d_%H%M%S_%f}.db"
    )

    with closing(sqlite3.connect(target)) as dst:
        conn.backup(dst)

        # SQLite's online backup API makes a consistent snapshot. Avoid a full
        # integrity_check across millions of proposal rows on each refresh.
        if dst.execute("SELECT 1 FROM sqlite_master LIMIT 1").fetchone() is None:
            raise RuntimeError("Backup is missing its database schema")

    return target


def check_schema(conn):
    required = {
        "customer_join": {
            "customer_row_id",
            "CustomerHKey",
            "CustomerH",
            "CatH",
            "TafzilS",
            "CustomerS",
            "CatS",
            "MatchStatus",
        },
        "canonical_customer": {
            "canonical_customer_id",
            "canonical_name",
            "final_category",
            "name_status",
            "category_status",
            "created_at",
            "updated_at",
        },
        "customer_identity": {
            "customer_row_id",
            "canonical_customer_id",
        },
        "match_decision": {
            "decision_id",
            "source_row_id",
            "candidate_row_id",
            "fuzzy_score",
            "decision",
            "algorithm_version",
        },
    }

    for table, expected in required.items():
        actual = {
            r["name"]
            for r in conn.execute(
                f'PRAGMA table_info("{table}")'
            )
        }

        if expected - actual:
            raise RuntimeError(
                f"{table}: missing columns "
                f"{sorted(expected - actual)}; stop."
            )

    if conn.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
        raise RuntimeError("Local database integrity check failed")

    if conn.execute("PRAGMA foreign_key_check").fetchall():
        raise RuntimeError("Existing foreign key violations")


def ensure_choice_columns(conn):
    columns = {
        r["name"]
        for r in conn.execute(
            "PRAGMA table_info(match_decision)"
        )
    }

    missing = [
        x
        for x in ("selected_name", "selected_category")
        if x not in columns
    ]

    if not missing:
        return False

    backup(conn, "before_draft_choice_columns")

    try:
        conn.execute("BEGIN IMMEDIATE")

        for column in missing:
            conn.execute(
                f"ALTER TABLE match_decision "
                f"ADD COLUMN {column} TEXT"
            )

        conn.commit()

    except Exception:
        conn.rollback()
        raise

    return True


def strval(value):
    if value is None:
        return None

    value = str(value).strip()

    return value if value else None


def unique(values):
    return list(
        dict.fromkeys(
            v for v in map(strval, values) if v
        )
    )


def row_names(row):
    return unique([
        row["CustomerH"],
        row["CustomerS"],
    ])


def rules(rows, field):
    if field == "name":
        sep = unique(r["CustomerS"] for r in rows)
        hist = unique(r["CustomerH"] for r in rows)

    elif field == "category":
        sep = unique(r["CatS"] for r in rows)
        hist = unique(r["CatH"] for r in rows)

    else:
        raise ValueError("Unknown field")

    opts = unique(sep + hist)

    if len(sep) == 1:
        return sep[0], "Auto", opts

    if len(sep) > 1:
        return None, "NeedsReview", opts

    if len(hist) == 1:
        return hist[0], "Auto", opts

    if len(hist) > 1:
        return None, "NeedsReview", opts

    return None, "Auto", opts


class DSU:
    def __init__(self, items):
        self.p = {
            int(x): int(x)
            for x in items
        }

    def find(self, x):
        x = int(x)

        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]

        return x

    def union(self, a, b):
        a = self.find(a)
        b = self.find(b)

        if a != b:
            self.p[max(a, b)] = min(a, b)


def components(conn, include_singletons=False):
    rows = [
        dict(r)
        for r in conn.execute(
            "SELECT * FROM customer_join "
            "ORDER BY customer_row_id"
        )
    ]

    byid = {
        r["customer_row_id"]: r
        for r in rows
    }

    dsu = DSU(byid)

    decisions = [
        tuple(r)
        for r in conn.execute(
            "SELECT source_row_id, candidate_row_id, decision "
            "FROM match_decision "
            "WHERE decision IN ('Approved', 'Rejected')"
        )
    ]

    used = set()

    for a, b, decision in decisions:
        if decision == "Approved":
            dsu.union(a, b)
            used.update((a, b))

    conflicts = [
        (a, b)
        for a, b, decision in decisions
        if decision == "Rejected"
        and dsu.find(a) == dsu.find(b)
    ]

    if conflicts:
        raise ValueError(
            "Approved matches conflict with Rejected pairs: "
            + str(conflicts[:5])
        )

    parts = defaultdict(list)

    for rowid, row in byid.items():
        if include_singletons or rowid in used:
            parts[dsu.find(rowid)].append(row)

    return parts, dsu, byid


def _reconcile_in_transaction(conn):
    """Reconcile approved connected components.

    Preserve existing canonical IDs whenever possible.

    Preserve manual choices on merges and splits according to
    the existing ownership rules.

    If merging components introduces different manual values for
    the same field, raise an error instead of setting the field
    to NULL.

    Must be called inside an active transaction.
    """

    parts, _, byid = components(
        conn,
        include_singletons=True,
    )

    old_map = {
        r[0]: r[1]
        for r in conn.execute(
            "SELECT customer_row_id, canonical_customer_id "
            "FROM customer_identity"
        )
    }

    old_can = {
        r["canonical_customer_id"]: dict(r)
        for r in conn.execute(
            "SELECT * FROM canonical_customer"
        )
    }

    group_ids = {
        root: [
            r["customer_row_id"]
            for r in rows
        ]
        for root, rows in parts.items()
    }

    row_group = {
        rowid: root
        for root, ids in group_ids.items()
        for rowid in ids
    }

    # A previous canonical ID can be retained by only one
    # successor component after a split.

    old_id_groups = defaultdict(
        lambda: defaultdict(int)
    )

    for rowid, cid in old_map.items():
        if rowid in row_group:
            old_id_groups[cid][row_group[rowid]] += 1

    old_owners = {}

    for cid, counts in old_id_groups.items():
        preferred = row_group.get(cid)

        old_owners[cid] = (
            preferred
            if preferred in counts
            else max(
                counts,
                key=lambda root: (
                    counts[root],
                    -root,
                ),
            )
        )

    targets = {}
    used_cids = set()

    # Existing larger components receive first priority
    # when retaining an existing canonical ID.

    for root in sorted(
        parts,
        key=lambda x: (-len(group_ids[x]), x),
    ):
        choices = {
            old_map[i]
            for i in group_ids[root]
            if i in old_map
            and old_owners.get(old_map[i]) == root
        }

        if choices:
            picked = min(
                choices,
                key=lambda c: (
                    c not in group_ids[root],
                    c,
                ),
            )

            targets[root] = picked
            used_cids.add(picked)

    # Allocate new IDs without recycling existing IDs.

    reserved = set(old_can) | used_cids

    next_id = max(
        [0, *reserved, *byid]
    ) + 1

    for root in sorted(parts):
        if root in targets:
            continue

        preferred = min(group_ids[root])

        if preferred not in reserved:
            cid = preferred
        else:
            cid = next_id
            next_id += 1

        targets[root] = cid
        reserved.add(cid)

    # Resolve final name and category.
    #
    # IMPORTANT:
    # Manual choices have priority over automatic rules.
    # Conflicting manual choices must never be silently
    # overwritten or cleared.

    for root, members in parts.items():
        cid = targets[root]

        old_ids = {
            old_map[i]
            for i in group_ids[root]
            if i in old_map
        }

        resolved_values = []

        for field, key, status_key in (
            ("name", "canonical_name", "name_status"),
            ("category", "final_category", "category_status"),
        ):
            auto, auto_status, _ = rules(
                members,
                field,
            )

            manual = unique(
                old_can[x][key]
                for x in old_ids
                if x in old_can
                and old_owners.get(x) == root
                and old_can[x][status_key] == "Manual"
            )

            if len(manual) == 1:
                resolved_values.extend((
                    manual[0],
                    "Manual",
                ))

            elif len(manual) > 1:
                # SAFETY FIX:
                # Never delete conflicting manual selections.
                # The caller rolls back the entire transaction.

                raise ValueError(
                    f"Conflicting manual {field} values "
                    f"while merging customer group "
                    f"{sorted(group_ids[root])}. "
                    f"Existing values: {manual}. "
                    "Resolve the conflict before approving "
                    "this merge."
                )

            else:
                resolved_values.extend((
                    auto,
                    auto_status,
                ))

        (
            name,
            name_status,
            category,
            category_status,
        ) = resolved_values

        old = old_can.get(cid)

        if old is None:
            conn.execute(
                """
                INSERT INTO canonical_customer (
                    canonical_customer_id,
                    canonical_name,
                    final_category,
                    name_status,
                    category_status
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    cid,
                    name,
                    category,
                    name_status,
                    category_status,
                ),
            )

        elif (
            old["canonical_name"],
            old["final_category"],
            old["name_status"],
            old["category_status"],
        ) != (
            name,
            category,
            name_status,
            category_status,
        ):
            conn.execute(
                """
                UPDATE canonical_customer
                SET
                    canonical_name = ?,
                    final_category = ?,
                    name_status = ?,
                    category_status = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE canonical_customer_id = ?
                """,
                (
                    name,
                    category,
                    name_status,
                    category_status,
                    cid,
                ),
            )

    # Update individual source-to-canonical mappings.

    updated = 0

    for root, ids in group_ids.items():
        cid = targets[root]

        for rowid in ids:
            previous = old_map.get(rowid)

            if previous is None:
                conn.execute(
                    """
                    INSERT INTO customer_identity (
                        customer_row_id,
                        canonical_customer_id
                    )
                    VALUES (?, ?)
                    """,
                    (rowid, cid),
                )

                updated += 1

            elif previous != cid:
                conn.execute(
                    """
                    UPDATE customer_identity
                    SET canonical_customer_id = ?
                    WHERE customer_row_id = ?
                    """,
                    (cid, rowid),
                )

                updated += 1

    # Delete orphan canonical records only after all
    # source identities have been reassigned.

    conn.execute(
        """
        DELETE FROM canonical_customer
        WHERE canonical_customer_id NOT IN (
            SELECT DISTINCT canonical_customer_id
            FROM customer_identity
        )
        """
    )

    if conn.execute(
        "PRAGMA foreign_key_check"
    ).fetchall():
        raise RuntimeError(
            "Foreign key check failed; "
            "transaction rolled back"
        )

    total = len(byid)

    mapped = conn.execute(
        "SELECT COUNT(*) FROM customer_identity"
    ).fetchone()[0]

    if mapped != total:
        raise RuntimeError(
            f"Mapping incomplete: {mapped} of {total}"
        )

    return {
        "source_records": total,
        "mapped": mapped,
        "changed_mappings": updated,
        "canonical_customers": conn.execute(
            "SELECT COUNT(*) FROM canonical_customer"
        ).fetchone()[0],
    }


def ensure_all_customers(conn):
    """Idempotently reconcile all source customers."""

    try:
        conn.execute("BEGIN IMMEDIATE")

        result = _reconcile_in_transaction(conn)

        conn.commit()

        return result

    except Exception:
        conn.rollback()
        raise


def rebuild(conn, include_singletons=False):
    """Backward-compatible incremental reconciliation.

    Must be called inside an active transaction.
    Does not reset reviewed matches.
    """

    return _reconcile_in_transaction(conn)[
        "canonical_customers"
    ]


def save_draft_choice(
    conn,
    source,
    candidate,
    field,
    selected,
):
    if field not in ("name", "category"):
        raise ValueError("Invalid choice field")

    a, b = sorted((
        int(source),
        int(candidate),
    ))

    column = (
        "selected_name"
        if field == "name"
        else "selected_category"
    )

    try:
        conn.execute("BEGIN IMMEDIATE")

        row = conn.execute(
            """
            SELECT decision
            FROM match_decision
            WHERE source_row_id = ?
              AND candidate_row_id = ?
            """,
            (a, b),
        ).fetchone()

        if row is None or row["decision"] != "Unresolved":
            raise ValueError(
                "Draft choices can only be edited "
                "for unresolved proposals"
            )

        conn.execute(
            f"""
            UPDATE match_decision
            SET {column} = ?
            WHERE source_row_id = ?
              AND candidate_row_id = ?
            """,
            (
                strval(selected),
                a,
                b,
            ),
        )

        conn.commit()

    except Exception:
        conn.rollback()
        raise


def _fast_approve_pair(conn, a, b, draft, merge_choices=None):
    """Merge only the two affected canonical components; no global rebuild."""
    merge_choices = merge_choices or {}
    if any(k not in ("name", "category") for k in merge_choices):
        raise ValueError("Invalid merge choice field")
    pair = conn.execute("""
        SELECT ia.canonical_customer_id AS a_cid,
               ib.canonical_customer_id AS b_cid
        FROM customer_identity ia
        JOIN customer_identity ib ON ib.customer_row_id = ?
        WHERE ia.customer_row_id = ?
    """, (b, a)).fetchone()
    if pair is None:
        raise RuntimeError("Both customers must be mapped before approval")
    ac, bc = pair['a_cid'], pair['b_cid']
    if ac != bc:
        # Reject constraints are global across the two previously independent
        # components; checking only the proposal endpoints is insufficient.
        crossing = conn.execute("""
            SELECT d.source_row_id, d.candidate_row_id
            FROM match_decision d
            JOIN customer_identity ia ON ia.customer_row_id = d.source_row_id
            JOIN customer_identity ib ON ib.customer_row_id = d.candidate_row_id
            WHERE d.decision = 'Rejected'
              AND NOT (d.source_row_id = ? AND d.candidate_row_id = ?)
              AND ((ia.canonical_customer_id = ? AND ib.canonical_customer_id = ?)
                OR (ia.canonical_customer_id = ? AND ib.canonical_customer_id = ?))
            LIMIT 1
        """, (a, b, ac, bc, bc, ac)).fetchone()
        if crossing:
            raise ValueError(
                'Cannot merge: an existing Rejected decision crosses the two groups: '
                f"{crossing['source_row_id']} / {crossing['candidate_row_id']}"
            )
        old = {cid: conn.execute(
            'SELECT * FROM canonical_customer WHERE canonical_customer_id=?',
            (cid,)).fetchone() for cid in (ac, bc)}
        for field, column, stat in (
            ('name', 'canonical_name', 'name_status'),
            ('category', 'final_category', 'category_status'),
        ):
            vals = unique(old[cid][column] for cid in (ac, bc)
                          if old[cid][stat] == 'Manual')
            if len(vals) > 1 and not strval(merge_choices.get(field)):
                raise ValueError(
                    f'Conflicting manual {field} choices: {vals}. '
                    'Choose the final value explicitly in the merge resolution panel.'
                )
        # Prefer the source-group ID when possible to minimize unrelated changes.
        # The canonical mapping is the durable identity; historical IDs do not change.
        winner, loser = (ac, bc) if ac < bc else (bc, ac)
        members = [dict(x) for x in conn.execute("""
            SELECT j.* FROM customer_join j
            JOIN customer_identity i USING(customer_row_id)
            WHERE i.canonical_customer_id IN (?, ?)
        """, (ac, bc))]
        final = {}
        for field, column, stat in (
            ('name', 'canonical_name', 'name_status'),
            ('category', 'final_category', 'category_status'),
        ):
            manual = unique(old[cid][column] for cid in (ac, bc)
                            if old[cid][stat] == 'Manual')
            override = strval(merge_choices.get(field))
            if override:
                final[column], final[stat] = override, 'Manual'
            elif manual:
                final[column], final[stat] = manual[0], 'Manual'
            else:
                final[column], final[stat], _ = rules(members, field)
        conn.execute("""
            UPDATE canonical_customer SET canonical_name=?, name_status=?,
                final_category=?, category_status=?, updated_at=CURRENT_TIMESTAMP
            WHERE canonical_customer_id=?
        """, (final['canonical_name'], final['name_status'],
              final['final_category'], final['category_status'], winner))
        conn.execute('UPDATE customer_identity SET canonical_customer_id=? WHERE canonical_customer_id=?',
                     (winner, loser))
        conn.execute('DELETE FROM canonical_customer WHERE canonical_customer_id=?', (loser,))
    else:
        winner = ac
    # An old saved draft must not overwrite an existing conflicting manual value.
    for field, value in (('name', draft['selected_name']), ('category', draft['selected_category'])):
        # A deliberate merge-panel resolution takes precedence over an old draft
        # associated with this proposal. Without an explicit resolution, preserve
        # all existing manual-choice conflict safeguards.
        if strval(merge_choices.get(field)):
            continue
        chosen = strval(value)
        if chosen is None:
            continue
        col, state = (('canonical_name', 'name_status') if field == 'name'
                      else ('final_category', 'category_status'))
        old = conn.execute(
            f'SELECT {col}, {state} FROM canonical_customer WHERE canonical_customer_id=?',
            (winner,)).fetchone()
        if old[state] == 'Manual' and strval(old[col]) != chosen:
            raise ValueError(f'Cannot approve: manual {field} {old[col]!r} conflicts with draft {chosen!r}')
        conn.execute(f"UPDATE canonical_customer SET {col}=?, {state}='Manual', updated_at=CURRENT_TIMESTAMP WHERE canonical_customer_id=?",
                     (chosen, winner))


def set_decision(conn, source, candidate, decision, merge_choices=None):
    """Fast local merge/decision. Full reconciliation only when undoing Approved."""
    if decision not in ('Approved', 'Rejected', 'Unresolved'):
        raise ValueError('Invalid decision')
    a, b = sorted((int(source), int(candidate)))
    if a == b:
        raise ValueError('Cannot match a row to itself')
    try:
        conn.execute('BEGIN IMMEDIATE')
        row = conn.execute("""SELECT decision, selected_name, selected_category
            FROM match_decision WHERE source_row_id=? AND candidate_row_id=?""",
            (a, b)).fetchone()
        if row is None:
            raise ValueError('Proposal not present in database')
        previous = row['decision']
        if previous == decision:
            conn.commit()
            return
        if decision == 'Approved':
            _fast_approve_pair(conn, a, b, row, merge_choices=merge_choices)
        elif previous == 'Approved':
            # Removing an approved edge might split a component.
            # Preserve the existing conservative reconciliation on this rare path.
            conn.execute("""UPDATE match_decision SET decision=?,
                decided_at=CASE WHEN ?='Unresolved' THEN NULL ELSE CURRENT_TIMESTAMP END
                WHERE source_row_id=? AND candidate_row_id=?""",
                (decision, decision, a, b))
            _reconcile_in_transaction(conn)
            conn.commit()
            return
        elif decision == 'Rejected':
            # No graph change, but cannot reject already-connected customers.
            ids = conn.execute("""SELECT i.canonical_customer_id FROM customer_identity i
                WHERE i.customer_row_id IN (?,?)""", (a, b)).fetchall()
            if len(ids) != 2 or ids[0][0] == ids[1][0]:
                raise ValueError('Cannot reject two members of an approved canonical group')
        conn.execute("""UPDATE match_decision SET decision=?,
            decided_at=CASE WHEN ?='Unresolved' THEN NULL ELSE CURRENT_TIMESTAMP END
            WHERE source_row_id=? AND candidate_row_id=?""",
            (decision, decision, a, b))
        conn.commit()
    except Exception:
        conn.rollback()
        raise


def group_for_pair(
    conn,
    a,
    b,
    approved_only=True,
):
    a = int(a)
    b = int(b)

    parts, dsu, byid = components(
        conn,
        False,
    )

    roots = {
        dsu.find(a),
        dsu.find(b),
    }

    if approved_only:
        return [
            byid[x]
            for x in sorted(byid)
            if dsu.find(x) == dsu.find(a)
        ]

    return [
        byid[x]
        for x in sorted(byid)
        if dsu.find(x) in roots
    ]


def save_choice(
    conn,
    customer_row_id,
    field,
    selected,
):
    if field not in ("name", "category"):
        raise ValueError("Invalid field")

    column = (
        "canonical_name"
        if field == "name"
        else "final_category"
    )

    status_column = (
        "name_status"
        if field == "name"
        else "category_status"
    )

    try:
        conn.execute("BEGIN IMMEDIATE")

        row = conn.execute(
            """
            SELECT canonical_customer_id
            FROM customer_identity
            WHERE customer_row_id = ?
            """,
            (int(customer_row_id),),
        ).fetchone()

        if row is None:
            raise ValueError(
                "Customer not mapped yet; reload the app"
            )

        cid = row[0]

        members = [
            dict(r)
            for r in conn.execute(
                """
                SELECT j.*
                FROM customer_join j
                JOIN customer_identity i
                    USING (customer_row_id)
                WHERE i.canonical_customer_id = ?
                """,
                (cid,),
            )
        ]

        auto, auto_status, _ = rules(
            members,
            field,
        )

        if selected == "__AUTO__":
            selected = auto
            state = auto_status

        elif (
            selected is None
            or selected == "__EMPTY__"
            or not strval(selected)
        ):
            selected = None
            state = "NeedsReview"

        else:
            selected = strval(selected)
            state = "Manual"

        conn.execute(
            f"""
            UPDATE canonical_customer
            SET
                {column} = ?,
                {status_column} = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE canonical_customer_id = ?
            """,
            (
                selected,
                state,
                cid,
            ),
        )

        conn.commit()

    except Exception:
        conn.rollback()
        raise


def publish_remaining(conn):
    """Publish all customers without resetting manual decisions."""

    return ensure_all_customers(conn)[
        "canonical_customers"
    ]
