"""Independent Streamlit page for editing canonical customer categories.

Install beside the existing app:
    Python/pages/2_Customer_Category_Editor.py
Only the existing matching_core.save_choice() writes category decisions.
Source rows and source categories are never edited.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import re
import unicodedata

import streamlit as st

from matching_core import backup, connect, database_path, save_choice, strval

st.set_page_config(page_title="Customer Category Editor", layout="wide")
st.title("Customer Category Editor")
st.caption("Local SQLite only · one category per canonical customer group · no Sepidar connection")

# Search normalization follows customer_matching_app.py's Arabic/Persian folding.
_TRANSLATE = str.maketrans({
    "ي": "ی", "ى": "ی", "ك": "ک", "أ": "ا", "إ": "ا",
    **{c: str(i) for i, c in enumerate("۰۱۲۳۴۵۶۷۸۹")},
    **{c: str(i) for i, c in enumerate("٠١٢٣٤٥٦٧٨٩")},
})


def normalize(value):
    txt = unicodedata.normalize("NFKC", str(value or "")).translate(_TRANSLATE).casefold()
    txt = "".join(c for c in txt if unicodedata.category(c) != "Mn")
    txt = re.sub(r"[\u200c\u200d\u200e\u200f]", "", txt)
    return " ".join(txt.split())


def no_category(value):
    return not str(value or "").strip()


def parse_created(value):
    if not value:
        return None
    try:
        # SQLite CURRENT_TIMESTAMP uses UTC; keep dates based on that convention.
        return datetime.fromisoformat(str(value).replace("Z", "+00:00")).date()
    except (ValueError, TypeError):
        return None


def read_data():
    # Read-only: do not accidentally create or migrate a database on page load.
    with connect(readonly=True) as db:
        canonical = [dict(x) for x in db.execute("""
            SELECT c.canonical_customer_id, c.canonical_name, c.final_category,
                   c.category_status, c.created_at, c.updated_at,
                   COUNT(i.customer_row_id) AS member_count,
                   MIN(i.customer_row_id) AS representative_row_id
            FROM canonical_customer c
            LEFT JOIN customer_identity i ON i.canonical_customer_id = c.canonical_customer_id
            GROUP BY c.canonical_customer_id
            ORDER BY c.created_at DESC, c.canonical_customer_id DESC
        """)]
        members = [dict(x) for x in db.execute("""
            SELECT i.canonical_customer_id, j.customer_row_id,
                   j.CustomerHKey, j.CustomerH, j.CatH,
                   j.TafzilS, j.CustomerS, j.CatS
            FROM customer_identity i
            JOIN customer_join j ON j.customer_row_id = i.customer_row_id
            ORDER BY i.canonical_customer_id, j.customer_row_id
        """)]
    groups = {}
    for row in members:
        groups.setdefault(int(row["canonical_customer_id"]), []).append(row)
    return canonical, groups


try:
    canonical, groups = read_data()
except Exception as exc:
    st.error(f"Cannot read local SQLite: {exc}")
    st.stop()

st.caption(f"Database: {database_path()}")

# Calendar-month based ranges cover the oldest existing canonical record.
def months_back(today, count):
    year = today.year
    month = today.month - count
    while month <= 0:
        year -= 1
        month += 12
    return datetime(year, month, 1, tzinfo=timezone.utc).date()


def month_span_to_oldest(rows, today):
    dates = [parse_created(r["created_at"]) for r in rows]
    dates = [d for d in dates if d is not None]
    if not dates:
        return 0
    oldest = min(dates)
    return max(1, (today.year - oldest.year) * 12 + today.month - oldest.month + 1)


today_utc = datetime.now(timezone.utc).date()
max_months = month_span_to_oldest(canonical, today_utc)
range_options = ["All dates", "Last 1 day", "Last 3 days", "Last 7 days", "Last 14 days"]
range_options.extend(f"Last {n} month" + ("" if n == 1 else "s")
                     for n in range(1, max_months + 1))
range_options.append("Custom range")

with st.container(border=True):
    col1, col2, col3 = st.columns([1.2, 1.5, 1.2])
    with col1:
        only_missing = st.checkbox("Only customers without category", value=True)
    with col2:
        search = st.text_input(
            "Search name / ID / Excel or Sepidar code / category",
            placeholder="Canonical name, source name, Excel ID, Sepidar ledger, category",
        )
    with col3:
        date_filter = st.selectbox("Canonical creation date (UTC)", range_options)
    start_date = end_date = None
    if date_filter == "Custom range":
        dr = st.date_input("Created between (inclusive, UTC)",
                           value=(today_utc - timedelta(days=30), today_utc))
        if isinstance(dr, (list, tuple)) and len(dr) == 2:
            start_date, end_date = dr
        else:
            st.info("Select both dates to filter.")
            st.stop()
    elif date_filter in ("Last 1 day", "Last 3 days", "Last 7 days", "Last 14 days"):
        days = int(date_filter.split()[1])
        start_date = today_utc - timedelta(days=days - 1)
        end_date = today_utc
    elif date_filter.startswith("Last "):
        months = int(date_filter.split()[1])
        # Includes complete calendar months, plus the current month-to-date.
        start_date = months_back(today_utc, months - 1)
        end_date = today_utc

needle = normalize(search)
filtered = []
for row in canonical:
    cid = int(row["canonical_customer_id"])
    if not row["representative_row_id"]:
        # A category decision requires at least one source member.
        continue
    if only_missing and not no_category(row["final_category"]):
        continue
    dt = parse_created(row["created_at"])
    if start_date is not None and (dt is None or not start_date <= dt <= end_date):
        continue
    if needle:
        searchable = [cid, row["canonical_name"], row["final_category"],
                      row["category_status"]]
        for member in groups.get(cid, []):
            searchable.extend(member.get(k) for k in (
                "customer_row_id", "CustomerHKey", "CustomerH", "CatH",
                "TafzilS", "CustomerS", "CatS"
            ))
        if not any(needle in normalize(val) for val in searchable if val is not None):
            continue
    filtered.append(row)

col_a, col_b, col_c = st.columns(3)
col_a.metric("Canonical groups shown", f"{len(filtered):,}")
col_b.metric("Missing categories (all groups)", f"{sum(no_category(x['final_category']) for x in canonical):,}")
col_c.metric("All canonical groups", f"{len(canonical):,}")

if not filtered:
    st.info("No canonical customer groups match these filters.")
    st.stop()

page_size = st.selectbox("Results per page", [20, 50, 100], index=0)
page_total = (len(filtered) + page_size - 1) // page_size
page_num = st.number_input("Page", min_value=1, max_value=page_total, value=1, step=1)
page_rows = filtered[(page_num - 1) * page_size:page_num * page_size]

# Source and canonical categories form the same suggested options used in the
# original page. Saving remains a direct call to matching_core.save_choice().
all_categories = sorted({strval(x) for x in (
    [r["final_category"] for r in canonical] +
    [m.get("CatH") for g in groups.values() for m in g] +
    [m.get("CatS") for g in groups.values() for m in g]
) if strval(x)}, key=normalize)


def apply_suggestion(cid):
    selected = st.session_state.get(f"category_select_{cid}")
    if selected:
        st.session_state[f"category_text_{cid}"] = selected


def save_row(cid, expected, value):
    value = value.strip()
    if not value:
        raise ValueError("Please enter a nonempty category.")
    if value in ("__AUTO__", "__EMPTY__"):
        raise ValueError("This value is reserved by the existing matching core.")

    with connect(readonly=True) as db:
        current = db.execute("""
            SELECT canonical_name, final_category, category_status, created_at
            FROM canonical_customer WHERE canonical_customer_id = ?
        """, (cid,)).fetchone()
        if current is None:
            raise RuntimeError("The customer group no longer exists. Reload the page.")
        if any(current[key] != expected[key] for key in (
            "canonical_name", "final_category", "category_status", "created_at"
        )):
            raise RuntimeError("The customer changed in another session. Reload before saving.")
        rep = db.execute("""
            SELECT MIN(customer_row_id) FROM customer_identity
            WHERE canonical_customer_id = ?
        """, (cid,)).fetchone()[0]
        if rep is None:
            raise RuntimeError("The group has no source records.")

    with connect() as writer:
        if not st.session_state.get("_category_backup_complete"):
            snapshot = backup(writer, "before_category_editor")
            st.session_state["_category_backup_complete"] = str(snapshot)
        # Existing core commits or rolls back this single-row transaction.
        save_choice(writer, int(rep), "category", value)

    with connect(readonly=True) as db:
        result = db.execute("""
            SELECT c.final_category, c.category_status
            FROM canonical_customer c
            JOIN customer_identity i ON i.canonical_customer_id = c.canonical_customer_id
            WHERE i.customer_row_id = ?
        """, (int(rep),)).fetchone()
        if result is None or result[0] != value or result[1] != "Manual":
            raise RuntimeError("Post-save verification failed. Inspect SQLite before continuing.")
    return value


if st.session_state.get("_category_save_success"):
    st.success(st.session_state.pop("_category_save_success"))

st.caption("Edit a category directly in its row. Choose an existing category or type a new one, then press Save on that row.")
widths = [0.75, 2.35, 1.4, 1.4, 0.8, 1.7, 0.75]
headers = ["Canonical ID", "Canonical name", "Current category", "Select category", "Status", "Type / edit category", "Action"]
header_cols = st.columns(widths, gap="small")
for col, label in zip(header_cols, headers):
    col.markdown(f"**{label}**")

for row in page_rows:
    cid = int(row["canonical_customer_id"])
    text_key = f"category_text_{cid}"
    select_key = f"category_select_{cid}"
    current_key = f"category_original_{cid}"
    current_value = row["final_category"] or ""

    # Persist drafts during pagination but reset after an actual database update.
    if current_key not in st.session_state or st.session_state[current_key] != current_value:
        st.session_state[current_key] = current_value
        st.session_state[text_key] = current_value
        st.session_state[select_key] = ""

    cols = st.columns(widths, gap="small", vertical_alignment="center")
    cols[0].write(str(cid))
    cols[1].write(row["canonical_name"] or "(unnamed)")
    cols[2].write(current_value or "—")
    cols[3].selectbox(
        f"Existing category for {cid}", [""] + all_categories,
        key=select_key, label_visibility="collapsed",
        format_func=lambda x: "— Select —" if x == "" else x,
        on_change=apply_suggestion, args=(cid,),
    )
    cols[4].caption(row["category_status"] or "—")
    cols[5].text_input(
        f"Edit final category for {cid}", key=text_key,
        label_visibility="collapsed", placeholder="Type category",
    )
    if cols[6].button("Save", key=f"category_save_{cid}", use_container_width=True):
        try:
            saved = save_row(cid, row, st.session_state[text_key])
            st.session_state["_category_save_success"] = (
                f"Saved canonical customer {cid}: {saved} (Manual)."
            )
            # On rerun, the changed database value resets row-local editors.
            st.rerun()
        except Exception as exc:
            st.error(f"Customer {cid}: {exc}")
    st.divider()

st.caption("Categories are written to canonical_customer in SQLite. Power BI DimCustomer updates after its source query refreshes.")
