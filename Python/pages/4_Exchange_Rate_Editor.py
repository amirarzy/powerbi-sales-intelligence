"""Monthly USD/IRR maintenance. Existing local SQLite database only."""
from pathlib import Path
from contextlib import closing
import sqlite3
import streamlit as st

DB = Path(__file__).resolve().parents[2] / 'SQL' / 'product_management.db'
MONTHS = ['فروردین','اردیبهشت','خرداد','تیر','مرداد','شهریور','مهر','آبان','آذر','دی','بهمن','اسفند']

def connect():
    return sqlite3.connect(DB.as_uri() + '?mode=rw', uri=True, timeout=10)

def read_rates(year):
    with closing(connect()) as c:
        return dict(c.execute('SELECT JalaliMonth, USD_IRR FROM exchange_rates WHERE JalaliYear=?', (year,)))

st.markdown('''<style>
[data-testid="stMainBlockContainer"], .block-container {max-width: 760px; margin-left: auto; margin-right: auto;}
[data-testid="stForm"] [data-testid="stTextInput"] {max-width: 220px;}
[data-testid="stForm"] [data-testid="stHorizontalBlock"] {align-items: center; gap: .75rem;}
[data-testid="stForm"] input {font-variant-numeric: tabular-nums;}
[data-testid="stNumberInput"] {max-width: 220px;}
</style>''', unsafe_allow_html=True)
st.title('Exchange Rate Editor')
st.caption('Monthly USD rates · Local SQLite only')
try:
    with closing(connect()) as c:
        years = [r[0] for r in c.execute('SELECT DISTINCT JalaliYear FROM exchange_rates')]
    year = int(st.number_input('Jalali year', min_value=1300, max_value=1500, value=max(years, default=1405), step=1))
    saved = read_rates(year)
except (sqlite3.Error, OSError) as exc:
    st.error(f'Local database error: {exc}')
    st.stop()

st.metric('Months with saved rates', f'{len(saved)} / 12')
revision = st.session_state.get('fx_editor_revision', 0)
snapshot_key = f'fx_snapshot_{year}_{revision}'
if snapshot_key not in st.session_state:
    st.session_state[snapshot_key] = saved.copy()
baseline = st.session_state[snapshot_key]


def parse_rate(value):
    value = value.strip().replace(',', '').replace('٬', '')
    if not value:
        return None
    if not value.isdecimal():
        raise ValueError('Enter a positive whole number.')
    rate = int(value)
    if not 0 < rate <= 10**12:
        raise ValueError('Rate must be between 1 and 1,000,000,000,000.')
    return rate


# Explicit text inputs avoid relying on editable dataframe cell behaviour.
with st.form(key=f'fx_form_{year}_{revision}'):
    header = st.columns([1, 2, 3])
    header[0].markdown('**Month**')
    header[1].markdown('**Month name**')
    header[2].markdown('**Dollar rate**')
    entered = {}
    for month, name in enumerate(MONTHS, start=1):
        cols = st.columns([1, 2, 3])
        cols[0].write(str(month))
        cols[1].write(name)
        entered[month] = cols[2].text_input(
            f'Dollar rate {month}',
            value=f"{baseline[month]:,}" if month in baseline else '',
            key=f'fx_rate_{year}_{month}_{revision}',
            label_visibility='collapsed',
            placeholder='Enter rate',
        )
    submitted = st.form_submit_button('Save changes', type='primary')

st.caption('Blank cells are not saved. Clearing a saved cell does not delete the rate.')
if submitted:
    try:
        changes = []
        for month, raw in entered.items():
            try:
                value = parse_rate(raw)
            except ValueError as exc:
                raise ValueError(f'Month {month}: {exc}') from exc
            if value is not None and baseline.get(month) != value:
                changes.append((year, month, value))
        with closing(connect()) as c:
            with c:
                c.execute('BEGIN IMMEDIATE')
                latest = dict(c.execute('SELECT JalaliMonth, USD_IRR FROM exchange_rates WHERE JalaliYear=?', (year,)))
                if latest != baseline:
                    raise ValueError('Rates changed in another session. Reload the page before saving.')
                c.executemany('''INSERT INTO exchange_rates (JalaliYear,JalaliMonth,USD_IRR,UpdatedAt)
                    VALUES (?,?,?,CURRENT_TIMESTAMP)
                    ON CONFLICT(JalaliYear,JalaliMonth) DO UPDATE SET
                    USD_IRR=excluded.USD_IRR, UpdatedAt=CURRENT_TIMESTAMP''', changes)
        st.session_state['fx_editor_revision'] = revision + 1
        st.session_state['fx_saved_message'] = f'{len(changes)} monthly rates saved.'
        st.rerun()
    except (sqlite3.Error, ValueError, OverflowError) as exc:
        st.error(f'Nothing saved: {exc}')
if 'fx_saved_message' in st.session_state:
    st.success(st.session_state.pop('fx_saved_message'))
st.caption(f'Database: {DB}')
