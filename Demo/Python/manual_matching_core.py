"""Manual canonical GROUP merge for the existing SportKala SQLite schema.

Additive module: does not modify existing fuzzy matching/source-sync scripts.
Only whole canonical groups may be merged; individual members cannot be detached.
"""
from __future__ import annotations

import re
import sqlite3
import unicodedata
from collections import defaultdict
from typing import Optional

from matching_core import _fast_approve_pair, rules, strval, unique

MANUAL_VERSION = "manual-canonical-group-merge-v1"
# Fuzzy review UI displays suggestions whose fuzzy_score >= 70.
# Zero score makes the structural manual edge invisible in that proposal list,
# while preserving it as an Approved edge for components()/reconciliation.
MANUAL_SCORE = 0.0
_TRANSLATE = str.maketrans({
    'ي': 'ی', 'ى': 'ی', 'ك': 'ک', 'أ': 'ا', 'إ': 'ا',
    **{x: str(i) for i, x in enumerate('۰۱۲۳۴۵۶۷۸۹')},
    **{x: str(i) for i, x in enumerate('٠١٢٣٤٥٦٧٨٩')},
})


def normalize_search(value) -> str:
    value = unicodedata.normalize('NFKC', str(value or '')).translate(_TRANSLATE).casefold()
    value = ''.join(c for c in value if unicodedata.category(c) != 'Mn')
    value = re.sub(r'[\u200c\u200d\u200e\u200f]', '', value)
    return ' '.join(value.split())


def _rows(conn):
    return [dict(r) for r in conn.execute("""
        SELECT j.customer_row_id,j.CustomerHKey,j.CustomerH,j.CatH,
               j.TafzilS,j.CustomerS,j.CatS,
               i.canonical_customer_id,c.canonical_name,c.final_category,
               c.name_status,c.category_status
        FROM customer_join AS j
        JOIN customer_identity AS i USING(customer_row_id)
        JOIN canonical_customer AS c USING(canonical_customer_id)
        ORDER BY i.canonical_customer_id,j.customer_row_id
    """)]


def search_groups(conn, term: str, limit: int = 75):
    """Search full group aliases, both origins, codes, category, row/group IDs.

    Return at most `limit` whole-group matches. Never return individual source
    records as separately actionable matching candidates.
    """
    term = normalize_search(term)
    if not term:
        return []
    result = {}
    for r in _rows(conn):
        cid = int(r['canonical_customer_id'])
        all_values = (r['CustomerH'],r['CustomerS'],r['CustomerHKey'],r['TafzilS'],
                      r['CatH'],r['CatS'],r['customer_row_id'],
                      r['canonical_name'],r['final_category'],cid)
        if any(term in normalize_search(x) for x in all_values if x is not None):
            if cid not in result:
                result[cid] = {'canonical_customer_id':cid,
                               'canonical_name':r['canonical_name'],
                               'final_category':r['final_category'],
                               'matched_by':[], 'member_count':0}
            hint = f"Excel {r['CustomerHKey'] or '-'}: {r['CustomerH'] or '-'} | Sepidar {r['TafzilS'] or '-'}: {r['CustomerS'] or '-'}"
            if hint not in result[cid]['matched_by'] and len(result[cid]['matched_by']) < 3:
                result[cid]['matched_by'].append(hint)
    if not result:
        return []
    counts = dict(conn.execute(
        'SELECT canonical_customer_id,COUNT(*) FROM customer_identity GROUP BY canonical_customer_id'))
    for cid, d in result.items():
        d['member_count'] = counts.get(cid,0)
    return list(result.values())[:max(1,int(limit))]


def group_details(conn, cid: int):
    cid = int(cid)
    meta = conn.execute('SELECT * FROM canonical_customer WHERE canonical_customer_id=?', (cid,)).fetchone()
    if meta is None:
        raise ValueError(f'Canonical group {cid} does not exist')
    members = [dict(x) for x in conn.execute("""
        SELECT j.* FROM customer_join AS j
        JOIN customer_identity AS i USING(customer_row_id)
        WHERE i.canonical_customer_id=? ORDER BY j.customer_row_id
    """, (cid,))]
    if not members:
        raise ValueError(f'Canonical group {cid} has no members')
    return dict(meta),members


def preview_merge(conn, left_id: int, right_id: int):
    left_id,right_id=int(left_id),int(right_id)
    if left_id==right_id:
        raise ValueError('Select two different canonical groups')
    left, lm = group_details(conn,left_id)
    right, rm = group_details(conn,right_id)
    combined=lm+rm
    auto_name,name_status,name_opts=rules(combined,'name')
    auto_cat,cat_status,cat_opts=rules(combined,'category')
    names=unique(name_opts+[left['canonical_name'],right['canonical_name']])
    cats=unique(cat_opts+[left['final_category'],right['final_category']])
    # A previous rejected link between ANY members blocks the whole group merge.
    conflict=conn.execute("""
        SELECT d.source_row_id,d.candidate_row_id FROM match_decision AS d
        JOIN customer_identity AS a ON a.customer_row_id=d.source_row_id
        JOIN customer_identity AS b ON b.customer_row_id=d.candidate_row_id
        WHERE d.decision='Rejected'
          AND ((a.canonical_customer_id=? AND b.canonical_customer_id=?)
            OR (a.canonical_customer_id=? AND b.canonical_customer_id=?))
        LIMIT 1
    """,(left_id,right_id,right_id,left_id)).fetchone()
    manual_conflicts={}
    for field,col,status in (('name','canonical_name','name_status'),
                              ('category','final_category','category_status')):
        vals=unique(d[col] for d in (left,right) if d[status]=='Manual')
        if len(vals)>1:manual_conflicts[field]=vals
    return {'left':left,'right':right,'left_members':lm,'right_members':rm,
            'name_options':names,'category_options':cats,
            'auto_name':auto_name,'auto_category':auto_cat,
            'manual_conflicts':manual_conflicts,
            'rejected_pair':tuple(conflict) if conflict else None,
            'total_members':len(combined)}


def approve_group_merge(conn, left_id: int, right_id: int,
                        final_name: str, final_category: str,
                        expected_left_members: Optional[int]=None,
                        expected_right_members: Optional[int]=None):
    """Atomic, idempotent-unsafe by design: same-group repeats are refused.

    Saves a zero-score Approved structural edge to persist full-group
    connectivity in matching_core.components() and future source refreshes.
    Existing fuzzy Approved/Rejected rows are untouched. Does not auto-backup
    a potentially multi-GB database. Call only after explicit UI confirmation.
    """
    left_id,right_id=int(left_id),int(right_id)
    final_name=strval(final_name)
    final_category=strval(final_category)
    if not final_name or not final_category:
        raise ValueError('Final name and category are both required')
    if left_id==right_id:
        raise ValueError('Cannot merge a canonical group with itself')
    try:
        conn.execute('BEGIN IMMEDIATE')
        p=preview_merge(conn,left_id,right_id)
        if p['rejected_pair']:
            raise ValueError(f"Merge blocked by prior Rejected decision {p['rejected_pair']}")
        if (expected_left_members is not None and
            len(p['left_members'])!=int(expected_left_members)) or (
            expected_right_members is not None and
            len(p['right_members'])!=int(expected_right_members)):
            raise ValueError('Group membership changed after preview; search and confirm again')
        # Canonical representative for each entire group; only these two endpoint
        # rows are used for durable connectivity; the underlying core merges ALL members.
        a=min(x['customer_row_id'] for x in p['left_members'])
        b=min(x['customer_row_id'] for x in p['right_members'])
        a,b=sorted((int(a),int(b)))
        previous=conn.execute("""
            SELECT decision,fuzzy_score FROM match_decision
            WHERE source_row_id=? AND candidate_row_id=?
        """,(a,b)).fetchone()
        if previous is not None and previous['decision'] in ('Approved','Rejected'):
            raise ValueError(f"Existing {previous['decision']} edge cannot be overwritten")
        # Pass empty draft to avoid carrying an outdated unresolved draft over a
        # deliberate manual name/category choice. Legacy transactional merge logic.
        _fast_approve_pair(conn,a,b,
            {'selected_name':None,'selected_category':None},
            merge_choices={'name':final_name,'category':final_category})
        if previous is None:
            conn.execute("""
                INSERT INTO match_decision
                (source_row_id,candidate_row_id,fuzzy_score,decision,algorithm_version,decided_at)
                VALUES (?,?,?,'Approved',?,CURRENT_TIMESTAMP)
            """,(a,b,MANUAL_SCORE,MANUAL_VERSION))
        else:
            conn.execute("""
                UPDATE match_decision SET decision='Approved', fuzzy_score=?,
                    algorithm_version=?,selected_name=?,selected_category=?,
                    decided_at=CURRENT_TIMESTAMP
                WHERE source_row_id=? AND candidate_row_id=?
            """,(MANUAL_SCORE,MANUAL_VERSION,final_name,final_category,a,b))
        survivor=min(left_id,right_id)
        after=conn.execute('SELECT COUNT(*) FROM customer_identity WHERE canonical_customer_id=?',
                           (survivor,)).fetchone()[0]
        if after!=p['total_members']:
            raise RuntimeError(f'Merge failed: expected {p["total_members"]} members, found {after}')
        if conn.execute('PRAGMA foreign_key_check').fetchall():
            raise RuntimeError('Foreign key check failed')
        conn.commit()
        return {'canonical_customer_id':survivor,'merged_members':after,
                'final_name':final_name,'final_category':final_category,
                'source_edge':(a,b)}
    except Exception:
        conn.rollback()
        raise


def approved_manual_matches(conn, term=''):
    """Find active manual edges by either endpoint, or ANY current group alias."""
    needle = normalize_search(term)
    rows = {int(r['customer_row_id']): r for r in _rows(conn)}
    groups = defaultdict(list)
    for r in rows.values():
        groups[int(r['canonical_customer_id'])].append(r)
    matches = []
    for record in conn.execute('''SELECT decision_id,source_row_id,candidate_row_id,
             decided_at,selected_name,selected_category,algorithm_version
             FROM match_decision WHERE decision='Approved'
             AND algorithm_version LIKE 'manual-canonical-group-merge-%'
             ORDER BY decided_at DESC,decision_id DESC'''):
        d = dict(record)
        left = rows.get(int(d['source_row_id']))
        right = rows.get(int(d['candidate_row_id']))
        if left is None or right is None:
            # Keep damaged history visible instead of silently hiding it.
            if not needle or any(needle in normalize_search(v) for v in d.values()):
                matches.append({**d, 'left':left, 'right':right, 'member_count':0})
            continue
        ids = {int(left['canonical_customer_id']),int(right['canonical_customer_id'])}
        members = [r for cid in ids for r in groups[cid]]
        if needle and not (any(needle in normalize_search(v) for v in d.values()) or
            any(needle in normalize_search(v) for r in members for v in r.values())):
            continue
        matches.append({**d,'left':left,'right':right,'member_count':len(members)})
    return matches


def preview_undo(conn, decision_id):
    """Compute the split from remaining Approved edges, never from name similarity."""
    edge = conn.execute('''SELECT * FROM match_decision WHERE decision_id=?
        AND decision='Approved' AND algorithm_version LIKE 'manual-canonical-group-merge-%' ''',
        (int(decision_id),)).fetchone()
    if edge is None:
        raise ValueError('Active manual match no longer exists.')
    edge = dict(edge)
    a,b = int(edge['source_row_id']),int(edge['candidate_row_id'])
    ids = dict(conn.execute('SELECT customer_row_id,canonical_customer_id FROM customer_identity WHERE customer_row_id IN (?,?)',(a,b)))
    if len(ids)!=2 or ids[a]!=ids[b]:
        raise ValueError('Manual link and canonical membership disagree; undo blocked.')
    cid = int(ids[a])
    meta,members = group_details(conn,cid)
    byid = {int(r['customer_row_id']):r for r in members}
    graph = {r:set() for r in byid}
    links = conn.execute('''SELECT d.decision_id,d.source_row_id,d.candidate_row_id,
            ia.canonical_customer_id AS ca,ib.canonical_customer_id AS cb
        FROM match_decision d
        LEFT JOIN customer_identity ia ON ia.customer_row_id=d.source_row_id
        LEFT JOIN customer_identity ib ON ib.customer_row_id=d.candidate_row_id
        WHERE d.decision='Approved' AND (ia.canonical_customer_id=? OR ib.canonical_customer_id=?)''',(cid,cid))
    edge_signature=[]
    for link in links:
        x,y=int(link['source_row_id']),int(link['candidate_row_id'])
        if x not in graph or y not in graph:
            raise ValueError('An approved edge crosses canonical groups; undo blocked.')
        edge_signature.append((int(link['decision_id']),x,y))
        if int(link['decision_id']) != int(decision_id):
            graph[x].add(y); graph[y].add(x)
    def walk(start):
        seen=set(); stack=[start]
        while stack:
            x=stack.pop()
            if x not in seen:
                seen.add(x); stack.extend(graph[x]-seen)
        return seen
    left,right=walk(a),walk(b)
    if left & right:
        raise ValueError('Another approved path still connects these customers. Undoing this link alone cannot split them.')
    if left | right != set(byid):
        raise ValueError('Current membership is not explained by approved links; safe split cannot be inferred.')
    parts=[]
    for ids_part in (left,right):
        part=[byid[x] for x in sorted(ids_part)]
        name,ns,names=rules(part,'name')
        cat,cs,cats=rules(part,'category')
        parts.append({'members':part,'ids':tuple(sorted(ids_part)),
                      'auto_name':name,'auto_category':cat,
                      'name_options':unique(names+[meta['canonical_name']]),
                      'category_options':unique(cats+[meta['final_category']])})
    signature=(cid,tuple(sorted(edge_signature)),tuple(sorted(byid)),
               tuple((k,meta.get(k)) for k in ('canonical_name','final_category','name_status','category_status','updated_at')),
               tuple(tuple((k,r.get(k)) for k in ('customer_row_id','CustomerHKey','CustomerH','CatH','TafzilS','CustomerS','CatS')) for r in members))
    return {'edge':edge,'meta':meta,'parts':parts,'signature':signature}


def undo_manual_match(conn, decision_id, expected_signature, choices):
    """Transaction-safe removal of one manual edge; require explicit values for both split groups.

    Reuse the same reconciliation routine as source_sync. Roll back unless actual
    memberships exactly match preview and every unrelated identity stays intact.
    Old pre-merge canonical metadata is not available in the legacy schema.
    """
    import matching_core as core
    if len(choices)!=2 or any(not strval(c.get(k)) for c in choices for k in ('name','category')):
        raise ValueError('Confirm a nonempty name and category for BOTH resulting groups.')
    try:
        conn.execute('BEGIN IMMEDIATE')
        p=preview_undo(conn,decision_id)
        if p['signature']!=expected_signature:
            raise ValueError('Data changed after preview; review again.')
        affected=set(p['parts'][0]['ids']) | set(p['parts'][1]['ids'])
        before=dict(conn.execute('SELECT customer_row_id,canonical_customer_id FROM customer_identity'))
        old_cid=int(p['meta']['canonical_customer_id'])
        unaffected_meta={r[0]:tuple(r[1:]) for r in conn.execute('''SELECT canonical_customer_id,canonical_name,final_category,name_status,category_status FROM canonical_customer WHERE canonical_customer_id<>?''',(old_cid,))}
        # Unresolved means cancellation, not a new rejection. Regeneration may
        # offer this pair again, but must not silently approve it.
        changed=conn.execute('''UPDATE match_decision SET decision='Unresolved',
            selected_name=NULL,selected_category=NULL,decided_at=NULL
            WHERE decision_id=? AND decision='Approved' AND algorithm_version LIKE 'manual-canonical-group-merge-%' ''',(int(decision_id),)).rowcount
        if changed!=1:
            raise RuntimeError('Manual decision changed; retry preview.')
        # Existing source_sync uses this routine under BEGIN IMMEDIATE.
        core._reconcile_in_transaction(conn)
        if not conn.in_transaction:
            raise RuntimeError('Unexpected reconciliation transaction behavior; inspect database before continuing.')
        after=dict(conn.execute('SELECT customer_row_id,canonical_customer_id FROM customer_identity'))
        if set(before)!=set(after) or any(after[r]!=before[r] for r in before if r not in affected):
            raise RuntimeError('Reconciliation changed unrelated customer identities; undo cancelled.')
        result=[]
        for part,choice in zip(p['parts'],choices):
            new_ids={after[r] for r in part['ids']}
            if len(new_ids)!=1:
                raise RuntimeError('Unexpected split; undo cancelled.')
            new_id=next(iter(new_ids))
            if {r for r,cid in after.items() if cid==new_id} != set(part['ids']):
                raise RuntimeError('Actual group differs from preview; undo cancelled.')
            conn.execute('''UPDATE canonical_customer SET canonical_name=?,final_category=?,
                name_status='Manual',category_status='Manual',updated_at=CURRENT_TIMESTAMP
                WHERE canonical_customer_id=?''',(strval(choice['name']),strval(choice['category']),new_id))
            result.append(new_id)
        if len(set(result))!=2 or old_cid not in result:
            raise RuntimeError('Expected two separate groups and retention of original canonical ID; undo cancelled.')
        after_meta={r[0]:tuple(r[1:]) for r in conn.execute('''SELECT canonical_customer_id,canonical_name,final_category,name_status,category_status FROM canonical_customer''')}
        if any(after_meta.get(k)!=v for k,v in unaffected_meta.items()):
            raise RuntimeError('Unrelated canonical values changed; undo cancelled.')
        if conn.execute('PRAGMA foreign_key_check').fetchall():
            raise RuntimeError('Foreign key check failed; undo cancelled.')
        if conn.execute('''SELECT 1 FROM customer_join j LEFT JOIN customer_identity i USING(customer_row_id)
            LEFT JOIN canonical_customer c USING(canonical_customer_id)
            WHERE c.canonical_customer_id IS NULL LIMIT 1''').fetchone():
            raise RuntimeError('Missing canonical mapping; undo cancelled.')
        conn.commit()
        return result
    except Exception:
        if conn.in_transaction:
            conn.rollback()
        raise
