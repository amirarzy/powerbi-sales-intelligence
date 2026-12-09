import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import math
import streamlit as st
import pandas as pd
from product_sync import DB, FIELDS, connect, config, qi, save_product

st.title('Product Category Management')
from product_sync import sync_from_open_powerbi
# Streamlit removes widget state for pages that are no longer rendered.
# This marker therefore triggers once on entry, not on each edit or Save.
entry_key = '_product_page_entry_final'
first_entry = entry_key not in st.session_state
st.checkbox('Product page session', value=True, key=entry_key, label_visibility='collapsed', disabled=True)
# Hide the internal marker visually without affecting other controls.
st.markdown('<style>.st-key-_product_page_entry_final {display:none}</style>', unsafe_allow_html=True)
if not DB.is_file():
    st.error('Run init_product_db.py first.'); st.stop()
if first_entry:
    try:
        with st.spinner('Reading ProductS from open Power BI Desktop...'):
            count = sync_from_open_powerbi()
        st.session_state['_product_sync_status_final'] = ('success', f'Loaded {count:,} products from Power BI.')
    except Exception as e:
        st.session_state['_product_sync_status_final'] = ('warning', f'Using last SQLite snapshot. {e}')
status = st.session_state.get('_product_sync_status_final')
if status:
    getattr(st, status[0])(status[1])
try:
    with connect() as c:
        m = config(c); pk, ck, pn = m['product_key'], m['category_key'], m['product_name']
        p = pd.read_sql_query('SELECT * FROM product_s', c)
        cat = pd.read_sql_query('SELECT * FROM product_category', c)
except Exception as e:
    st.error(str(e)); st.stop()
if p.empty:
    st.info('No saved product snapshot yet. Open the correct Power BI file, then reopen this page.')
    st.stop()
# Display labels only; SQLite continues to store the original numeric codes.
PROFIT_LABELS = {0: 'متغیر', 1: 'Low', 2: 'High'}
PROFIT_CODES = {label: code for code, label in PROFIT_LABELS.items()}
def profit_label(value):
    if pd.isna(value) or not str(value).strip():
        return None
    if value in PROFIT_CODES:
        return value
    try:
        number = float(value)
        if number in PROFIT_LABELS:
            return PROFIT_LABELS[number]
    except (ValueError, TypeError):
        pass
    return str(value)
cat['ProfitabilityLevel'] = cat['ProfitabilityLevel'].map(profit_label)
options = {f: sorted({str(v) for v in cat[f].dropna() if str(v).strip()}, key=str.casefold) for f in FIELDS}
options['ProfitabilityLevel'] = ['High', 'Low', 'متغیر']
rows = p[[pk,pn]].rename(columns={pk:'code',pn:'name'}).merge(cat[[ck]+FIELDS].rename(columns={ck:'code'}), on='code', how='left', indicator=True, validate='one_to_one')
new = rows['_merge'].eq('left_only')
incomplete = ~new & rows[FIELDS].apply(lambda col: col.isna() | col.astype(str).str.strip().eq('')).any(axis=1)
a,b,d = st.columns(3)
a.metric('New', int(new.sum())); b.metric('Incomplete', int(incomplete.sum())); d.metric('All products', len(rows))
mode = st.radio('Filter', ['New','Incomplete','Categorized','All'], horizontal=True)
search = st.text_input('Search code or product name')
size = st.selectbox('Rows per page', [20,50,100])
mask = {'New':new,'Incomplete':incomplete,'Categorized':~(new|incomplete),'All':pd.Series(True,index=rows.index)}[mode]
rows = rows[mask]
if search.strip():
    rows = rows[rows['code'].str.contains(search.strip(),case=False,regex=False,na=False) | rows['name'].astype(str).str.contains(search.strip(),case=False,regex=False,na=False)]
sort_order = st.radio('Sort by product code', ['Ascending', 'Descending'], horizontal=True)
rows = rows.sort_values('code', ascending=(sort_order == 'Ascending'), kind='stable')
if 'product_saved_message' in st.session_state: st.success(st.session_state.pop('product_saved_message'))
if rows.empty: st.info('No matching products.'); st.stop()
page = st.number_input('Page', min_value=1, max_value=max(1,math.ceil(len(rows)/size)), step=1, key=f'page_{mode}_{search}_{size}_{sort_order}_{len(rows)}')
widths = [1.3,3,2,2,1.7,0.8]
for cell,label in zip(st.columns(widths), ['Product code','Product name',*FIELDS,'Action']): cell.markdown(f'**{label}**')
for _,r in rows.iloc[(page-1)*size:page*size].iterrows():
    key = r['code']
    # Separate form per row; no global save.
    with st.form('row_'+key, border=False):
        cells = st.columns(widths)
        cells[0].write(key); cells[1].write('' if pd.isna(r['name']) else str(r['name']))
        values = {}
        for cell,f in zip(cells[2:5],FIELDS):
            current = None if pd.isna(r[f]) or not str(r[f]).strip() else str(r[f])
            choices = list(options[f])
            if current is not None and current not in choices: choices.append(current)
            with cell:
                values[f] = st.selectbox(f, choices, index=choices.index(current) if current is not None else None, accept_new_options=(f != 'ProfitabilityLevel'), key=f'{key}_{f}', label_visibility='collapsed', placeholder='Select or type')
        with cells[5]: submitted = st.form_submit_button('Save')
        if submitted:
            try:
                selected = values['ProfitabilityLevel']
                if selected is not None and selected not in PROFIT_CODES:
                    raise ValueError('Select High, Low or متغیر for profitability.')
                values['ProfitabilityLevel'] = PROFIT_CODES.get(selected)
                save_product(key, values)
            except Exception as e: st.error(str(e))
            else:
                st.session_state['product_saved_message'] = f'Saved: {key}'
                st.rerun()
    st.divider()
