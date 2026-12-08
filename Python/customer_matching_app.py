"""Streamlit row-by-row customer matching. Local SQLite ONLY."""
import math
import sqlite3
import re
import unicodedata
import streamlit as st
from generate_matches import auto_generate, MIN_SCORE, ALGORITHM_VERSION
from matching_core import (
    connect, check_schema, components, rules, unique, set_decision,
    save_choice, save_draft_choice, ensure_choice_columns, publish_remaining, ensure_all_customers, backup, database_path
)

st.set_page_config(page_title='Customer Match Review | Sales Intelligence',layout='wide',initial_sidebar_state='collapsed')
st.title('Customer Match Review')
st.caption('Fuzzy matching and manual review · Local SQLite only · No connection to Sepidar')

# Streamlit reruns the script for every button, text input and filter change.
# An expensive fuzzy calculation must NOT run on those ordinary reruns.
# A new browser session (including a browser hard refresh) starts with
# empty session_state and triggers one initial calculation.
initial_load = not st.session_state.get("matching_initialized", False)

try:
    conn = connect()
    if initial_load:
        # Avoid full PRAGMA integrity_check on every page launch.
        from generate_matches import _quick_schema
        _quick_schema(conn)
        ensure_choice_columns(conn)
except Exception as exc:
    st.error(f"Local database error: {exc}")
    st.stop()

# Only the two search lookup indexes are required by the indexed either-side
# query. Do not construct multi-column indexes over >1m proposals on startup.
if initial_load:
    conn.execute('CREATE INDEX IF NOT EXISTS idx_match_source_id ON match_decision(source_row_id)')
    conn.execute('CREATE INDEX IF NOT EXISTS idx_match_candidate_id ON match_decision(candidate_row_id)')
    conn.commit()

# A deliberate action to re-scan changed names, canonical names, or identities.
# Ordinary approvals, edits, pagination, and widget reruns never trigger this.
refresh_clicked = st.button(
    "Refresh Suggestions",
    key="refresh_fuzzy_explicit",
    help="Rebuild Unresolved suggestions; preserve all Approved and Rejected decisions. Exclude generic customers.",
)
st.caption(
    "Fuzzy matching runs once when you open/reload the page, or when you "
    "press Refresh Suggestions. Approve/Reject, Save, search and pagination "
    "do not start a fuzzy scan."
)

if initial_load or refresh_clicked:
    try:
        # Reconcile before generation: canonical names and group membership
        # must reflect the latest approved links. Never repeat on normal reruns.
        # Do not rebuild all canonical groups on every page load. Existing
        # identities and manually chosen canonical names must remain untouched.
        missing_identity = conn.execute('''SELECT 1 FROM customer_join j LEFT JOIN customer_identity i
            ON j.customer_row_id=i.customer_row_id
            WHERE i.customer_row_id IS NULL LIMIT 1''').fetchone()
        if missing_identity:
            with st.spinner("Synchronizing new customer identities..."):
                ensure_all_customers(conn)
        with st.spinner("Checking historical, Sepidar and canonical suggestions..."):
            refresh_result = auto_generate(conn)
        st.session_state["matching_initialized"] = True
        st.session_state.pop("_cached_count_key", None)
        if refresh_result.get("changed"):
            st.success(
                f"Suggestions updated: {refresh_result['new']:,} new pairs; "
                f"{refresh_result.get('removed', 0):,} previous Unresolved proposals replaced; Approved/Rejected preserved. "
                f"Minimum score {MIN_SCORE:.0f}%, no per-customer limit."
            )
        elif refresh_clicked:
            st.info("Suggestions already match the latest saved data; no new scan needed.")
    except Exception as exc:
        st.error(f"Customer matching synchronization failed: {exc}")
        conn.close()
        st.stop()

st.markdown('''<style>
.block-container {max-width: 1800px; padding-top: 1.2rem}
[data-testid="stHorizontalBlock"] {align-items:center}
hr {margin: .4rem 0}
</style>''', unsafe_allow_html=True)

n_total=conn.execute('SELECT COUNT(*) FROM customer_join').fetchone()[0]
n_prop=conn.execute('SELECT COUNT(*) FROM match_decision').fetchone()[0]
n_approved=conn.execute("SELECT COUNT(*) FROM match_decision WHERE decision='Approved'").fetchone()[0]
n_rejected=conn.execute("SELECT COUNT(*) FROM match_decision WHERE decision='Rejected'").fetchone()[0]
n_mapped=conn.execute('SELECT COUNT(*) FROM customer_identity').fetchone()[0]

k1,k2,k3,k4,k5=st.columns(5)
k1.metric('Source records',f'{n_total:,}')
k2.metric('Match proposals',f'{n_prop:,}')
k3.metric('Approved',f'{n_approved:,}')
k4.metric('Rejected',f'{n_rejected:,}')
k5.metric('Mapped source records',f'{n_mapped:,}')

if not n_prop:
    st.info('No match proposals meet the 70% similarity threshold.')
    st.stop()

with st.expander('How to review matches', expanded=False):
    st.markdown('''
- Review **Approve** or **Reject** directly in each row. No selection means **Unresolved**.
- Pick one of the suggested names/categories, or edit the text directly and click **Save**. Choices work even when no default is suggested.
- Algorithm suggestions are preselected when a unique value can be determined; otherwise leave the dropdown blank.
- For Unresolved pairs, choices are saved as drafts; approval applies them to the final customer.
- Approved links produce canonical customers in the local database.
- Clicking an active decision again returns it to Unresolved.
- Canonical names also participate in fuzzy suggestions across independent groups.
- No maximum suggestions per customer; use filters to review them.
- Recomputing suggestions preserves Approved and Rejected decisions. Only Unresolved proposals (including drafts) are replaced. Generic-customer groups are excluded from new suggestions; canonical manual names/categories remain unchanged.
''')

p1,p2,p3=st.columns([1,1.1,1.6])
with p1:
    page_size=st.selectbox('Rows per page',[20,50,100],index=0)
with p2:
    status=st.selectbox('Review status',['All','Unresolved','Approved','Rejected'])
with p3:
    score_cut=st.slider('Minimum displayed similarity',70,100,70,step=5)

st.markdown('**Search customer proposals**')
search_any=st.text_input('Search either side',placeholder='Name / canonical name / Excel ID / Sepidar ledger',key='any_search')
search_source_col,search_candidate_col=st.columns(2)
with search_source_col:
    search_source=st.text_input('Source customer search',placeholder='Source name / canonical name / Excel ID / Sepidar ledger',key='source_search')
with search_candidate_col:
    search_candidate=st.text_input('Candidate customer search',placeholder='Candidate name / canonical name / Excel ID / Sepidar ledger',key='candidate_search')

# Normalize search terms because SQLite LIKE does not fold Persian/Arabic letters.
_ARABIC_FOLD = str.maketrans({
    'ي': 'ی', 'ى': 'ی', 'ك': 'ک', 'أ': 'ا', 'إ': 'ا',
    **{x: str(i) for i, x in enumerate('۰۱۲۳۴۵۶۷۸۹')},
    **{x: str(i) for i, x in enumerate('٠١٢٣٤٥٦٧٨٩')},
})

def normalize_search(value):
    value = unicodedata.normalize('NFKC', str(value or '')).translate(_ARABIC_FOLD).casefold()
    value = ''.join(c for c in value if unicodedata.category(c) != 'Mn')
    value = re.sub(r'[\u200c\u200d\u200e\u200f]', '', value)
    return ' '.join(value.split())

# Search must operate on entire canonical groups. A generated suggestion may
# be attached to a different source-row member than the one the user searched.
_search_evidence = {}
def matched_customer_ids(term):
    needle = normalize_search(term)
    if not needle:
        return None
    result = conn.execute('''
        SELECT j.customer_row_id, j.CustomerH, j.CustomerS,
               j.CustomerHKey, j.TafzilS, c.canonical_name,
               i.canonical_customer_id
        FROM customer_join AS j
        LEFT JOIN customer_identity AS i ON i.customer_row_id=j.customer_row_id
        LEFT JOIN canonical_customer AS c ON c.canonical_customer_id=i.canonical_customer_id
    ''')
    # Materialize 7k-ish source rows once. Expanding all canonical-group
    # members (not just the matching source row) is essential for Excel IDs.
    customer_rows = list(result)
    exact_matches = []
    matched_groups = set()
    for r in customer_rows:
        fields = (r['CustomerH'], r['CustomerS'], r['CustomerHKey'],
                  r['TafzilS'], r['canonical_name'], r['customer_row_id'],
                  r['canonical_customer_id'])
        if any(needle in normalize_search(x) for x in fields if x is not None):
            exact_matches.append(int(r['customer_row_id']))
            if r['canonical_customer_id'] is not None:
                group = int(r['canonical_customer_id'])
                matched_groups.add(group)
                _search_evidence.setdefault(group, []).append(
                    f"Excel {r['CustomerHKey']}: {r['CustomerH']}" if r['CustomerHKey'] is not None
                    else f"Sepidar {r['TafzilS']}: {r['CustomerS']}"
                )
    expanded = set(exact_matches)
    for r in customer_rows:
        if r['canonical_customer_id'] is not None and int(r['canonical_customer_id']) in matched_groups:
            expanded.add(int(r['customer_row_id']))
    return sorted(expanded)

any_ids = matched_customer_ids(search_any)
source_ids = matched_customer_ids(search_source)
candidate_ids = matched_customer_ids(search_candidate)

# Make the scope of each search visible. All populated filters are combined.
if any(x.strip() for x in (search_any, search_source, search_candidate)):
    matched_labels = []
    if any_ids is not None:
        matched_labels.append(f"Either side: {len(any_ids):,} customer records")
    if source_ids is not None:
        matched_labels.append(f"Source: {len(source_ids):,} customer records")
    if candidate_ids is not None:
        matched_labels.append(f"Candidate: {len(candidate_ids):,} customer records")
    st.caption(' · '.join(matched_labels) + ' · Active searches are combined with AND')

for table, ids in (('_match_any', any_ids), ('_match_source', source_ids),
                   ('_match_candidate', candidate_ids)):
    if ids is not None:
        conn.execute(f'CREATE TEMP TABLE IF NOT EXISTS {table} (customer_row_id INTEGER PRIMARY KEY)')
        conn.execute(f'DELETE FROM {table}')
        if ids:
            conn.executemany(f'INSERT INTO {table}(customer_row_id) VALUES (?)',
                             ((x,) for x in ids))

# TEMP-table inserts/deletes start an implicit SQLite write transaction.
# Close it before any action handler calls BEGIN IMMEDIATE (Approve/Reject/Save).
# Without this commit, clicking Approve after searching raises:
# 'cannot start a transaction within a transaction'.
conn.commit()

# Turn either-side search into indexed proposal IDs before count/pagination.
# Avoid an OR scan of the million-row match_decision table.
if any_ids is not None:
    conn.execute('CREATE TEMP TABLE IF NOT EXISTS _match_any_pairs (decision_id INTEGER PRIMARY KEY)')
    conn.execute('DELETE FROM _match_any_pairs')
    if any_ids:
        conn.execute('''
            INSERT OR IGNORE INTO _match_any_pairs(decision_id)
            SELECT d.decision_id
            FROM _match_any AS m
            JOIN match_decision AS d INDEXED BY idx_match_source_id
              ON d.source_row_id = m.customer_row_id
        ''')
        conn.execute('''
            INSERT OR IGNORE INTO _match_any_pairs(decision_id)
            SELECT d.decision_id
            FROM _match_any AS m
            JOIN match_decision AS d INDEXED BY idx_match_candidate_id
              ON d.candidate_row_id = m.customer_row_id
        ''')

# Both INSERT OR IGNORE statements above also start an implicit transaction.
# It must be closed before Streamlit renders interactive action buttons.
conn.commit()

where=['d.fuzzy_score >= ?']
params=[score_cut]
if status!='All':
    where.append('d.decision=?')
    params.append(status)
where.append("(d.decision != 'Unresolved' OR ia.canonical_customer_id IS NULL OR ib.canonical_customer_id IS NULL OR ia.canonical_customer_id != ib.canonical_customer_id)")
if any_ids is not None:
    where.append('d.decision_id IN (SELECT decision_id FROM _match_any_pairs)')
if source_ids is not None:
    where.append('d.source_row_id IN (SELECT customer_row_id FROM _match_source)')
if candidate_ids is not None:
    where.append('d.candidate_row_id IN (SELECT customer_row_id FROM _match_candidate)')

base="""FROM match_decision d
 JOIN customer_join a ON a.customer_row_id=d.source_row_id
 JOIN customer_join b ON b.customer_row_id=d.candidate_row_id
 LEFT JOIN customer_identity ia ON ia.customer_row_id=a.customer_row_id
 LEFT JOIN canonical_customer ca ON ca.canonical_customer_id=ia.canonical_customer_id
 LEFT JOIN customer_identity ib ON ib.customer_row_id=b.customer_row_id
 LEFT JOIN canonical_customer cb ON cb.canonical_customer_id=ib.canonical_customer_id
 WHERE """+' AND '.join(where)

# An exact COUNT(*) over 1m+ joined proposals after every click is costly.
# Reuse it until the search/filter changes. Counts may be off by a small number
# after approvals; use Refresh Suggestions to rebuild the count if needed.
count_key=(status,score_cut,search_any,search_source,search_candidate)
if st.session_state.get('_cached_count_key') != count_key:
    # New filters always start at the first page; otherwise searching from
    # page 1,000 can appear to return irrelevant/end-of-list results.
    st.session_state.page = 1
    st.session_state['_cached_count_key'] = count_key
    st.session_state['_cached_count'] = conn.execute('SELECT COUNT(*) '+base,params).fetchone()[0]
count=st.session_state['_cached_count']
if (search_any.strip() or search_source.strip() or search_candidate.strip()) and count == 0:
    st.info('No proposals meet the active search and filter conditions. Clear the other search fields, set Review status to All, or lower the similarity slider to 70%.')
pages=max(1,math.ceil(count/page_size))
if 'page' not in st.session_state:st.session_state.page=1
st.session_state.page=min(st.session_state.page,pages)
nav1,nav2,nav3=st.columns([1,1,4])
with nav1:
    if st.button('Previous',disabled=st.session_state.page<=1):
        st.session_state.page-=1
        st.rerun()
with nav2:
    if st.button('Next',disabled=st.session_state.page>=pages):
        st.session_state.page+=1
        st.rerun()
with nav3:
    st.caption(f'Page {st.session_state.page:,} of {pages:,} · {count:,} matching proposals')

query=("""SELECT d.decision_id,d.source_row_id,d.candidate_row_id,d.fuzzy_score,d.decision,
  a.CustomerH AS a_h,a.CustomerS AS a_s,a.CatH AS a_ch,a.CatS AS a_cs,
  a.CustomerHKey AS a_hkey,a.TafzilS AS a_skey,
  b.CustomerH AS b_h,b.CustomerS AS b_s,b.CatH AS b_ch,b.CatS AS b_cs,
  b.CustomerHKey AS b_hkey,b.TafzilS AS b_skey,
  ca.canonical_name AS a_canonical_name, ca.canonical_customer_id AS a_canonical_id,
  cb.canonical_name AS b_canonical_name, cb.canonical_customer_id AS b_canonical_id,
  d.selected_name,d.selected_category,d.algorithm_version
  """+base+""" ORDER BY d.fuzzy_score DESC,d.decision_id ASC LIMIT ? OFFSET ?""")
items=[dict(r) for r in conn.execute(query,params+[page_size,(st.session_state.page-1)*page_size])]

parts,dsu,byid=components(conn,False)
all_component_members={}
for rowid in byid:
    all_component_members.setdefault(dsu.find(rowid),[]).append(byid[rowid])
canon_by_row={r['customer_row_id']:dict(r) for r in conn.execute('''SELECT i.customer_row_id,c.*
 FROM customer_identity i JOIN canonical_customer c USING(canonical_customer_id)''')}

cols=st.columns([2.25,2.25,.65,1.15,2.3,1.9],gap='small')
for c,label in zip(cols,['Source customer','Candidate customer','Similarity','Decision','Final customer name','Final category']):
    c.markdown('**'+label+'**')
st.divider()

def row_label(h,s,hkey,skey,canonical_name=None,canonical_id=None):
    bits=[]
    if s:bits.append(f'Sepidar: {s} (ledger {skey or "—"})')
    if h:bits.append(f'Excel: {h} (ID {hkey or "—"})')
    if canonical_name:bits.append(f'Canonical: {canonical_name} (ID {canonical_id})')
    return '  |  '.join(bits) if bits else 'No name'

def ensure_session_backup():
    if 'matching_backup' not in st.session_state:
        st.session_state.matching_backup=str(backup(conn,'before_review_session'))

def persisted_choice(source, candidate, decision, field):
    """Read saved value and its status from SQLite, not the widget state."""
    if decision == 'Approved':
        column = 'canonical_name' if field == 'name' else 'final_category'
        status_column = 'name_status' if field == 'name' else 'category_status'
        record = conn.execute(f"""
            SELECT c.{column} AS value, c.{status_column} AS status
            FROM customer_identity AS i
            JOIN canonical_customer AS c
              ON c.canonical_customer_id = i.canonical_customer_id
            WHERE i.customer_row_id = ?
        """, (source,)).fetchone()
    elif decision == 'Unresolved':
        column = 'selected_name' if field == 'name' else 'selected_category'
        record = conn.execute(f"""
            SELECT {column} AS value, 'Draft' AS status
            FROM match_decision
            WHERE source_row_id = ? AND candidate_row_id = ?
        """, tuple(sorted((source, candidate)))).fetchone()
    else:
        raise ValueError('Rejected proposals do not have editable choices.')
    if record is None:
        raise RuntimeError('Saved choice not found in SQLite after update.')
    return record['value'], record['status']


def persist_choice(source, candidate, decision, field, value):
    """Persist and verify the chosen value, reporting success only after readback."""
    try:
        ensure_session_backup()
        text_value = str(value).strip() if value is not None else None
        text_value = text_value or None
        if decision == 'Approved':
            save_choice(conn, source, field, text_value)
        elif decision == 'Unresolved':
            save_draft_choice(conn, source, candidate, field, text_value)
        else:
            raise ValueError('Rejected proposals cannot be edited.')

        saved, saved_status = persisted_choice(source, candidate, decision, field)
        if saved != text_value:
            raise RuntimeError(f'Saved {field} differs from the requested value.')
        if decision == 'Approved' and saved_status != 'Manual':
            raise RuntimeError(f'Saved {field} did not receive Manual status.')
        st.session_state.pop('last_error', None)
        st.session_state['last_saved'] = f'{field.title()} verified in SQLite ({saved_status}).'
        return True
    except Exception as exc:
        st.session_state['last_error'] = str(exc)
        return False


def render_editable_choice(source, candidate, decision, field, choices, current, status=None):
    """Always show an editable suggestion picker, text box, and explicit Save.

    Changing a suggestion does not write to SQLite. Only Save does.
    """
    slug = 'name' if field == 'name' else 'category'
    pair_key = f'{slug}_{source}_{candidate}'
    option_key = f'option_{pair_key}'
    edit_key = f'edit_{pair_key}'
    fp_key = f'fingerprint_{pair_key}'
    disabled = decision == 'Rejected'

    suggestions = list(dict.fromkeys(
        str(x).strip() for x in choices if x is not None and str(x).strip()
    ))
    if current is not None and str(current).strip() and str(current).strip() not in suggestions:
        suggestions.append(str(current).strip())

    options = [''] + suggestions
    normalized_current = str(current).strip() if current is not None else ''
    fingerprint = (decision, normalized_current, status, tuple(suggestions))
    # Streamlit removes widget keys when a row is hidden by a filter or page
    # change, but the non-widget fingerprint can survive. Restore missing
    # widget state from SQLite even when the fingerprint has not changed.
    if (st.session_state.get(fp_key) != fingerprint
            or option_key not in st.session_state
            or edit_key not in st.session_state):
        st.session_state[fp_key] = fingerprint
        st.session_state[option_key] = normalized_current if normalized_current in options else ''
        st.session_state[edit_key] = normalized_current

    if decision == 'Approved':
        st.caption('Saved: ' + (normalized_current or '—') +
                   (f' ({status})' if status else ''))

    def copy_suggestion_to_editor():
        # Does not save: only an explicit Save button writes to SQLite.
        st.session_state[edit_key] = st.session_state[option_key]

    st.selectbox(
        'Suggested ' + slug,
        options=options,
        key=option_key,
        disabled=disabled,
        format_func=lambda x: '— Select a suggestion —' if x == '' else x,
        on_change=copy_suggestion_to_editor,
        label_visibility='collapsed',
    )

    st.text_input(
        'Edit final ' + slug,
        key=edit_key,
        placeholder='Type final ' + slug + ' here',
        disabled=disabled,
        label_visibility='collapsed',
    )

    if st.button('Save ' + slug, key=f'save_{pair_key}', disabled=disabled, use_container_width=True):
        text_value = st.session_state[edit_key].strip()
        if not text_value:
            st.session_state['last_error'] = (
                f'Empty {slug} was not saved. Enter a value or explicitly use automatic rule.'
            )
        elif persist_choice(source, candidate, decision, field, text_value):
            st.rerun()

    if decision == 'Approved':
        if st.button('Use automatic rule', key=f'auto_{pair_key}', use_container_width=True):
            try:
                ensure_session_backup()
                save_choice(conn, source, field, '__AUTO__')
                saved, saved_status = persisted_choice(source, candidate, decision, field)
                if saved_status == 'Manual':
                    raise RuntimeError('Automatic rule was not restored.')
                st.session_state['last_saved'] = f'{field.title()} reset to {saved_status}.'
                st.session_state.pop('last_error', None)
                st.rerun()
            except Exception as exc:
                st.session_state['last_error'] = str(exc)


for item in items:
    a,b=item['source_row_id'],item['candidate_row_id']
    state=item['decision']
    first_members=all_component_members[dsu.find(a)]
    second_members=all_component_members[dsu.find(b)]
    merged=first_members if dsu.find(a)==dsu.find(b) else first_members+second_members
    auto_name,ns,name_opts=rules(merged,'name')
    auto_cat,cs,cat_opts=rules(merged,'category')
    name_opts=unique(name_opts+[canon_by_row[r['customer_row_id']]['canonical_name'] for r in merged if r['customer_row_id'] in canon_by_row])
    cat_opts=unique(cat_opts+[canon_by_row[r['customer_row_id']]['final_category'] for r in merged if r['customer_row_id'] in canon_by_row])
    canon=canon_by_row.get(a) if state=='Approved' else None
    current_name=(canon['canonical_name'] if canon else
                  item['selected_name'] if item['selected_name'] is not None else auto_name)
    current_cat=(canon['final_category'] if canon else
                 item['selected_category'] if item['selected_category'] is not None else auto_cat)
    # Detect independent canonical groups with genuinely different manually
    # selected values. The user must resolve these differences explicitly.
    conflict_values = {}
    if state != 'Approved' and item['a_canonical_id'] != item['b_canonical_id']:
        ca = canon_by_row.get(a)
        cb = canon_by_row.get(b)
        if ca and cb:
            for field, column, stat_col in (
                ('name', 'canonical_name', 'name_status'),
                ('category', 'final_category', 'category_status'),
            ):
                vals = unique([
                    rec[column] for rec in (ca, cb)
                    if rec[stat_col] == 'Manual'
                ])
                if len(vals) > 1:
                    conflict_values[field] = vals
                # A saved draft can conflict even with only ONE manual canonical value.
                draft = item['selected_name' if field == 'name' else 'selected_category']
                if vals and draft is not None and str(draft).strip() and draft not in vals:
                    conflict_values[field] = unique(vals + [draft])
    has_conflict = bool(conflict_values)
    row_error = None
    c=st.columns([2.25,2.25,.65,1.15,2.3,1.9],gap='small',vertical_alignment='center')
    with c[0]:
        st.write(row_label(item['a_h'],item['a_s'],item['a_hkey'],item['a_skey'],item['a_canonical_name'],item['a_canonical_id']))
        st.caption('Source row '+str(a))
        if search_any.strip() or search_source.strip():
            evidence = _search_evidence.get(item['a_canonical_id'], [])
            if evidence:
                st.caption('Matched group member: ' + ' | '.join(dict.fromkeys(evidence[:2])))
    with c[1]:
        st.write(row_label(item['b_h'],item['b_s'],item['b_hkey'],item['b_skey'],item['b_canonical_name'],item['b_canonical_id']))
        st.caption('Source row '+str(b))
        if search_any.strip() or search_candidate.strip():
            evidence = _search_evidence.get(item['b_canonical_id'], [])
            if evidence:
                st.caption('Matched group member: ' + ' | '.join(dict.fromkeys(evidence[:2])))
    with c[2]:
        st.write(f"{item['fuzzy_score']:.0f}%")
        if item['algorithm_version'] != ALGORITHM_VERSION:
            st.caption("Previous scoring model")
    with c[3]:
        yes,no=st.columns(2,gap='small')
        with yes:
            if st.button('✓',key=f'yes_{a}_{b}',type='primary' if state=='Approved' else 'secondary',help='Resolve the manual-name/category conflict below before approval' if has_conflict else 'Approve match',disabled=has_conflict,use_container_width=True):
                try:
                    ensure_session_backup()
                    set_decision(conn,a,b,'Unresolved' if state=='Approved' else 'Approved')
                    st.session_state.pop('_cached_count_key',None)
                    st.rerun()
                except Exception as exc:row_error=str(exc)
        with no:
            if st.button('✕',key=f'no_{a}_{b}',type='primary' if state=='Rejected' else 'secondary',help='Reject match',use_container_width=True):
                try:
                    ensure_session_backup()
                    set_decision(conn,a,b,'Unresolved' if state=='Rejected' else 'Rejected')
                    st.session_state.pop('_cached_count_key',None)
                    st.rerun()
                except Exception as exc:row_error=str(exc)
        st.caption(state)
    with c[4]:
        render_editable_choice(a,b,state,'name',name_opts,current_name,canon['name_status'] if canon else None)
        if state=='Approved' and canon and canon['name_status']=='NeedsReview':
            st.caption('Name selection required')
    with c[5]:
        render_editable_choice(a,b,state,'category',cat_opts,current_cat,canon['category_status'] if canon else None)
        if state=='Approved' and canon and canon['category_status']=='NeedsReview':
            st.caption('Category selection required')
    if row_error:
        st.error(row_error)
    if has_conflict:
        # Put the explanation and controls across the FULL page width, rather
        # than squeezing a multi-line error into the tiny Decision column.
        with st.container(border=True):
            st.warning('These two existing customer groups have different manually saved final values. Choose the correct final value before merging. Nothing will change until you confirm.')
            fields = st.columns(2)
            merge_inputs = {}
            for idx, (field, values) in enumerate(conflict_values.items()):
                with fields[idx]:
                    st.markdown('**Final ' + field + ' for both groups**')
                    suggestion_key = f'merge_suggestion_{field}_{a}_{b}'
                    input_key = f'merge_final_{field}_{a}_{b}'
                    if input_key not in st.session_state:
                        st.session_state[input_key] = values[0]
                    def update_selection(target=input_key, selector=suggestion_key):
                        st.session_state[target] = st.session_state[selector]
                    st.selectbox('Existing manual choices', values,
                                 key=suggestion_key, on_change=update_selection)
                    st.text_input('Chosen final ' + field + ' (editable)',
                                  key=input_key)
                    merge_inputs[field] = input_key
            if st.button('Approve merge with these final choices',
                         key=f'merge_approve_{a}_{b}', type='primary'):
                selections = {field: st.session_state[key].strip()
                              for field, key in merge_inputs.items()}
                if not all(selections.values()):
                    st.error('Please enter a final value for each conflicting field.')
                else:
                    try:
                        ensure_session_backup()
                        set_decision(conn, a, b, 'Approved', merge_choices=selections)
                        st.session_state.pop('_cached_count_key',None)
                        st.rerun()
                    except Exception as exc:
                        st.error(str(exc))
    st.divider()

if st.session_state.get('last_error'):
    st.error(st.session_state.pop('last_error'))
if st.session_state.get('last_saved'):
    st.success(st.session_state.pop('last_saved'))

st.subheader('Publish final customers')
st.write('All source records are now mapped automatically, including Unresolved/Rejected/no-proposal customers. Publishing runs the same idempotent validation without clearing data.')
st.caption('Local SQLite only. Incremental sync never clears the canonical or identity tables.')
with st.expander('Publish unmatched source records'):
    confirm=st.checkbox('I understand unresolved records remain separate in the published output.')
    if st.button('Publish final output',disabled=not confirm):
        try:
            bkp=backup(conn,'before_final_publish')
            num=publish_remaining(conn)
            st.success(f'Published {num} canonical customers. Backup: {bkp}')
            st.rerun()
        except Exception as exc:st.error(str(exc))

st.caption('Local database: '+str(database_path()))
conn.close()
