"""Independent Streamlit page for manual *whole canonical group* matching.

Install as Python/pages/1_Manual_Matching.py beside existing customer_matching_app.py.
Existing Python modules, fuzzy scores and Power BI queries are not modified.
"""
import sys
from pathlib import Path

import streamlit as st

# Streamlit executes pages/ files with their own script directory. Parent folder
# is needed for importing existing matching_core and additive manual_matching_core.
PYTHON_DIR = Path(__file__).resolve().parents[1]
if str(PYTHON_DIR) not in sys.path:
    sys.path.insert(0,str(PYTHON_DIR))

from matching_core import connect, save_choice
from manual_matching_core import (search_groups, preview_merge, approve_group_merge,
    approved_manual_matches, preview_undo, undo_manual_match, group_details)

st.set_page_config(page_title='Manual Customer Matching',layout='wide')
st.title('Manual Customer Matching')
st.caption('Merge whole canonical groups; no individual source member moves. SQLite only. Existing fuzzy engine remains unchanged.')

try:
    conn=connect()
except Exception as exc:
    st.error(f'Cannot open customer database: {exc}')
    st.stop()

mode=st.radio('Mode', ['New manual match','Approved manual matches'], horizontal=True)
if st.session_state.get('manual_history_message'):
    st.success(st.session_state.pop('manual_history_message'))

if mode == 'Approved manual matches':
    st.subheader('Search approved manual matches')
    term=st.text_input('Search previous matches',placeholder='Name / canonical name / Excel ID / Sepidar ledger / canonical ID / decision ID',key='manual_history_search')
    matches=approved_manual_matches(conn,term)
    st.caption(f'{len(matches):,} approved manual links found. Search includes all current group members.')
    if not matches:
        conn.close()
        st.stop()
    page_size=st.selectbox('Matches per page',[20,50,100],key='manual_history_page_size')
    pages=max(1,(len(matches)+page_size-1)//page_size)
    search_key=(term,page_size)
    if st.session_state.get('manual_history_search_key')!=search_key:
        st.session_state['manual_history_page']=1
        st.session_state['manual_history_search_key']=search_key
    st.session_state['manual_history_page']=min(st.session_state.get('manual_history_page',1),pages)
    page=st.number_input('Page',min_value=1,max_value=pages,step=1,key='manual_history_page')
    batch=matches[(page-1)*page_size:page*page_size]
    def endpoint(r):
        if r is None:return '(missing source)'
        return ' | '.join(str(v) for v in (r['CustomerH'],r['CustomerS'],f"Excel {r['CustomerHKey']}" if r['CustomerHKey'] is not None else None,f"Sepidar {r['TafzilS']}" if r['TafzilS'] is not None else None) if v)
    st.dataframe([{'Match ID':d['decision_id'],'Left source':endpoint(d['left']),
        'Right source':endpoint(d['right']),'Current canonical':d['left']['canonical_name'] if d['left'] else None,
        'Canonical ID':d['left']['canonical_customer_id'] if d['left'] else None,
        'Members':d['member_count'],'Approved at':d['decided_at']} for d in batch],hide_index=True,use_container_width=True)
    byid={d['decision_id']:d for d in batch}
    selected_id=st.selectbox('Select a manual match',options=list(byid),format_func=lambda x:f"#{x} | {endpoint(byid[x]['left'])} ↔ {endpoint(byid[x]['right'])}",key='manual_history_selected')
    d=byid[selected_id]
    st.caption('Approved edges are shown, not historical snapshots of deleted canonical groups.')
    if not d['left'] or not d['right'] or d['left']['canonical_customer_id']!=d['right']['canonical_customer_id']:
        st.error('Inconsistent identity mapping. Editing blocked.')
        conn.close(); st.stop()
    cid=d['left']['canonical_customer_id']
    meta,members=group_details(conn,cid)
    st.write(f"Current canonical #{cid}: {meta['canonical_name']} | {meta['final_category']}")
    with st.expander('All current group members'):
        st.dataframe(members,hide_index=True,use_container_width=True)
    with st.expander('Reset manual name or category'):
        st.caption('Reset applies to the whole current canonical group, not just the selected edge. Automatic rules may require review.')
        confirm_reset=st.checkbox('I confirm resetting the selected field for all members',key=f'reset_confirm_{selected_id}_{cid}')
        cols=st.columns(2)
        for col,field,stat in zip(cols,('name','category'),('name_status','category_status')):
            with col:
                st.caption(f'Current status: {meta[stat]}')
                if st.button('Reset '+field.title(),key=f'history_reset_{field}_{selected_id}',disabled=not confirm_reset or meta[stat]!='Manual'):
                    try:
                        save_choice(conn,members[0]['customer_row_id'],field,'__AUTO__')
                        updated,_=group_details(conn,cid)
                        if updated[stat]=='Manual':raise RuntimeError('Automatic rule was not restored.')
                        st.session_state['manual_history_message']=f'{field.title()} reset to {updated[stat]}.'
                        conn.close(); st.rerun()
                    except Exception as exc:st.error(str(exc))
    st.divider()
    st.subheader('Undo Match — preview')
    st.warning('Undo removes only the chosen manual edge. Old names, categories and IDs were not fully archived; this is a reviewed split, not an exact historical restore.')
    try:
        p=preview_undo(conn,selected_id)
    except Exception as exc:
        st.info(str(exc)); conn.close(); st.stop()
    import hashlib
    signature_key=hashlib.sha256(repr(p['signature']).encode()).hexdigest()[:16]
    choices=[]
    for i,(col,part) in enumerate(zip(st.columns(2),p['parts'])):
        with col:
            st.markdown(f"**Resulting group {i+1} — {len(part['members'])} member(s)**")
            st.dataframe([{k:r.get(k) for k in ('customer_row_id','CustomerHKey','CustomerH','CatH','TafzilS','CustomerS','CatS')} for r in part['members']],hide_index=True,use_container_width=True)
            name=st.text_input('Final name',value=part['auto_name'] or '',key=f'undo_name_{selected_id}_{signature_key}_{i}')
            category=st.text_input('Final category',value=part['auto_category'] or '',key=f'undo_cat_{selected_id}_{signature_key}_{i}')
            st.caption('Name suggestions: '+ ' | '.join(str(x) for x in part['name_options'] if x))
            st.caption('Category suggestions: '+ ' | '.join(str(x) for x in part['category_options'] if x))
            choices.append({'name':name,'category':category})
    st.info('The selected manual link becomes Unresolved. All other approved links remain. One group must retain the current canonical ID; the other may receive a new ID. Refresh Power BI after a successful split.')
    confirm=st.checkbox('I have checked BOTH resulting groups and their final values.',key=f'undo_confirm_{selected_id}_{signature_key}')
    if st.button('Undo Match',type='primary',disabled=not confirm or any(not v.strip() for c in choices for v in c.values()),key=f'undo_{selected_id}_{signature_key}'):
        try:
            result=undo_manual_match(conn,selected_id,p['signature'],choices)
            st.session_state['manual_history_message']=f'Manual match cancelled. Resulting canonical IDs: {result}. Refresh Power BI.'
            st.session_state.pop('_cached_count_key',None)
            conn.close(); st.rerun()
        except Exception as exc:st.error(f'Undo failed: {exc}')
    conn.close(); st.stop()

st.warning('A manual Approve is a persistent group merge. Close other database writers during approval. Use Approved manual matches to review and undo a manual link.')

lcol,rcol=st.columns(2,gap='large')
selected={}
for side,col,label in [('left',lcol,'Left group'),('right',rcol,'Right group')]:
    with col:
        st.subheader(label)
        q=st.text_input('Search '+label, key=f'manual_query_{side}',
            placeholder='Customer / canonical name / Excel ID / Sepidar ledger / category / row ID')
        if not q.strip():
            st.info('Enter a search term to find canonical groups.')
            selected[side]=None
            continue
        matches=search_groups(conn,q,75)
        if not matches:
            st.info('No matching canonical groups found.')
            selected[side]=None
            continue
        if len(matches)==75:
            st.caption('First 75 matching groups shown. Refine the search to narrow results.')
        ids=[int(x['canonical_customer_id']) for x in matches]
        key=f'manual_selected_{side}'
        if st.session_state.get(key) not in ids:
            st.session_state[key]=ids[0]
        byid={int(x['canonical_customer_id']):x for x in matches}
        cid=st.selectbox('Select canonical group',ids,key=key,
            format_func=lambda x: (
                f'#{x} | {byid[x]["canonical_name"] or "(unnamed)"} | '
                f'{byid[x]["final_category"] or "(uncategorized)"} | '
                f'{byid[x]["member_count"]} member(s)'))
        d=byid[cid]
        for h in d['matched_by']:
            st.caption('Found in: '+h)
        selected[side]=cid

left_id,right_id=selected['left'],selected['right']
if left_id is None or right_id is None:
    st.info('Find and select one canonical group on each side.')
    conn.close()
    st.stop()
if left_id==right_id:
    st.info('Both sides are already members of the same canonical group. Choose another group.')
    conn.close()
    st.stop()

try:
    p=preview_merge(conn,left_id,right_id)
except Exception as exc:
    st.error(str(exc))
    conn.close()
    st.stop()

st.divider()
st.subheader('Preview whole-group merge')
a,b=st.columns(2)
for target,meta,members in ((a,p['left'],p['left_members']), (b,p['right'],p['right_members'])):
    with target:
        st.markdown(f"**Canonical #{meta['canonical_customer_id']}** — {meta['canonical_name'] or '(unnamed)'}")
        st.caption(f"Category: {meta['final_category'] or '-'} | Members: {len(members)} | "
                   f"Name status: {meta['name_status']} | Category status: {meta['category_status']}")
        with st.expander('Show all source members',expanded=False):
            st.dataframe([{'Row ID':r['customer_row_id'], 'Excel ID':r['CustomerHKey'],
                'Excel name':r['CustomerH'], 'Excel category':r['CatH'],
                'Sepidar ledger':r['TafzilS'], 'Sepidar name':r['CustomerS'],
                'Sepidar category':r['CatS']} for r in members],hide_index=True,use_container_width=True)

if p['rejected_pair']:
    st.error('Approval BLOCKED: existing Rejected decision between these groups: '
             +str(p['rejected_pair'])+'. Resolve that decision explicitly in the Fuzzy review first.')
    conn.close()
    st.stop()

if p['manual_conflicts']:
    st.warning('Existing manual choices conflict between these groups. Explicit final values below will take precedence.')

pair_key=f'{min(left_id,right_id)}_{max(left_id,right_id)}'
if st.session_state.get('manual_active_pair')!=pair_key:
    st.session_state['manual_active_pair']=pair_key
    # Prefer an existing explicit manual choice, otherwise trusted auto rule,
    # otherwise a suggested value; users may edit the text freely.
    def initial(field):
        col='canonical_name' if field=='name' else 'final_category'
        status='name_status' if field=='name' else 'category_status'
        opts=p['name_options'] if field=='name' else p['category_options']
        for meta in (p['left'],p['right']):
            if meta[status]=='Manual' and meta[col]:return meta[col]
        value=p['auto_name'] if field=='name' else p['auto_category']
        return value or (opts[0] if opts else '')
    st.session_state['manual_final_name']=initial('name')
    st.session_state['manual_final_category']=initial('category')
    st.session_state['manual_confirm_merge']=False

st.subheader('Final canonical details')
c1,c2=st.columns(2)
with c1:
    name_options=['']+p['name_options']
    choice_name=st.selectbox('Existing name suggestions',name_options,key='manual_name_suggestion',
        format_func=lambda x:x if x else 'Select a suggestion (optional)')
    if st.button('Use selected name',disabled=not choice_name):
        st.session_state['manual_final_name']=choice_name
        st.rerun()
    name=st.text_input('Final canonical name (editable)',key='manual_final_name')
with c2:
    cat_options=['']+p['category_options']
    choice_cat=st.selectbox('Existing category suggestions',cat_options,key='manual_category_suggestion',
        format_func=lambda x:x if x else 'Select a suggestion (optional)')
    if st.button('Use selected category',disabled=not choice_cat):
        st.session_state['manual_final_category']=choice_cat
        st.rerun()
    cat=st.text_input('Final category (editable)',key='manual_final_category')

st.info(f"Will merge ALL {len(p['left_members'])} left members with ALL {len(p['right_members'])} right members "
        f"into ONE canonical identity. No original customer_join rows will be deleted.")
confirm=st.checkbox('I checked both groups and approve merging ALL their members.',
                    key='manual_confirm_merge')
if st.button('Approve full-group merge',type='primary',disabled=not confirm or not name.strip() or not cat.strip()):
    try:
        result=approve_group_merge(conn,left_id,right_id,name,cat,
            expected_left_members=len(p['left_members']),
            expected_right_members=len(p['right_members']))
        st.success(f"Approved. Canonical #{result['canonical_customer_id']} now contains "
                   f"{result['merged_members']} source records. "
                   f"Final name: {result['final_name']}; category: {result['final_category']}.")
        # Force explicit reselection; old cached groups must not be used again.
        for key in ('manual_selected_left','manual_selected_right','manual_active_pair',
                    'manual_confirm_merge','manual_final_name','manual_final_category'):
            st.session_state.pop(key,None)
        st.caption('Open Fuzzy Matching and use Refresh Suggestions when you want to rebuild unresolved candidate pairs. '
                   'The merged group participates as one canonical group; its member rows are not separate proposals.')
    except Exception as exc:
        st.error(f'Nothing was saved. Approval failed and was rolled back: {exc}')

conn.close()
