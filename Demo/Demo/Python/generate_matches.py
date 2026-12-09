"""Versioned, fast, identity-aware matching. Local SQLite only.

Rebuilding proposals preserves Approved AND Rejected decision rows and never
modifies customer_join, customer_identity, canonical_customer or manual fields.
Only Unresolved proposals are replaced on a changed/forced generation.
Generic ('مشتری متفرقه') customer groups are never proposed for matching.
"""
import hashlib
import json
import math
import os
import re
import sqlite3
import unicodedata
from collections import Counter, defaultdict
from itertools import combinations
from datetime import datetime
from rapidfuzz import fuzz
from matching_core import connect, backup, row_names, database_path

MIN_SCORE = 70.0
ALGORITHM_VERSION = 'group-evidence-keep-rejected-exclude-generic-v9.0'
GENERIC = frozenset('''کلینیک فیزیوتراپی فیزیوتراپیست مرکز مطب درمانگاه بیمارستان
خانم آقای اقای دکتر جناب محترم شرکت موسسه مجموعه فروشگاه باشگاه ورزشی
آقا اقای آقای مهندس حاج آقاي خدمات درمانی پزشکی پزشک و در از به با ال ای'''.split())
_DIGITS = str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩', '01234567890123456789')


def normalize(value):
    if value is None: return ''
    s = unicodedata.normalize('NFKC', str(value)).translate(_DIGITS)
    s = s.translate(str.maketrans({'ي':'ی','ى':'ی','ك':'ک','ة':'ه','ۀ':'ه','ؤ':'و','أ':'ا','إ':'ا'}))
    s = ''.join(c for c in s if not unicodedata.combining(c))
    s = s.replace('\u200c', ' ').replace('\u200f',' ').replace('\u200e',' ')
    s = re.sub(r'[^\w]+', ' ', s.casefold(), flags=re.UNICODE)
    return ' '.join(s.split())


def significant_tokens(name):
    return tuple(t for t in normalize(name).split() if t not in GENERIC and len(t) >= 2)


# Roles that refer TO another business are not aliases OF that business.
# A referral agent must not be merged with the business they refer to.
_REFERRAL_MARKERS = frozenset({'معرف', 'معرفی', 'معرفی‌کننده', 'واسطه', 'نماینده'})
_GENERIC_CUSTOMER_MARKERS = ('مشتری متفرقه', 'مشتری متفرقه ورزشی')

def is_generic_customer(name):
    return 'مشتری متفرقه' in normalize(name)



def _roles(name):
    n = normalize(name)
    t = set(n.split())
    return ('referral' if t.intersection(_REFERRAL_MARKERS) else 'direct',
            'generic_customer' if any(n.startswith(x) for x in _GENERIC_CUSTOMER_MARKERS) else 'named')


def _identity_role_compatible(a, b):
    # Shared referral target is NOT evidence that two introducers are the same
    # person, or that an introducer IS the target clinic.
    ra, rb = _roles(a), _roles(b)
    if ra != rb:
        return False
    if ra[0] == 'referral':
        def introducer(name):
            tokens = normalize(name).split()
            pre = []
            for token in tokens:
                if token in _REFERRAL_MARKERS:
                    break
                if token not in GENERIC:
                    pre.append(token)
            return ' '.join(pre)
        pa, pb = introducer(a), introducer(b)
        if not pa or not pb or fuzz.ratio(pa, pb) < 92:
            return False
    if ra[1] == 'generic_customer':
        # "مشتری متفرقه" and "مشتری متفرقه-فیزیوتراپی X"
        # refer to different accounts; an appended specific customer cannot
        # be merged with the generic account solely on the generic prefix.
        na, nb = normalize(a), normalize(b)
        if na != nb and (na in ('مشتری متفرقه', 'مشتری متفرقه ورزشی') or
                             nb in ('مشتری متفرقه', 'مشتری متفرقه ورزشی')):
            return False
    return True


def numeric_groups(name):
    return tuple(re.findall(r'\d+', normalize(name)))


def _token_weight(token, frequency=None, total=1):
    # Distinctive, infrequent words are far more influential than generic ones.
    # Frequency is per unique name, not per pair; never let a shared title win.
    rarity = math.log1p(total / (1.0 + (frequency or {}).get(token, 0))) if frequency else 1.0
    return max(1.0, math.sqrt(len(token))) * min(4.0, 0.6 + rarity)


def conservative_score(a, b, frequency=None, total=1):
    na, nb = normalize(a), normalize(b)
    if not na or not nb: return 0.0
    if not _identity_role_compatible(a, b): return 0.0
    ta, tb = significant_tokens(a), significant_tokens(b)
    # Generic word overlaps must never establish an identity.
    if not ta or not tb: return 0.0
    if numeric_groups(a) != numeric_groups(b): return 0.0
    if na == nb: return 100.0
    wa = [_token_weight(t, frequency, total) for t in ta]
    wb = [_token_weight(t, frequency, total) for t in tb]
    matches, used = [], set()
    for i in sorted(range(len(ta)), key=lambda k: wa[k], reverse=True):
        options = [(fuzz.ratio(ta[i], u), j) for j, u in enumerate(tb) if j not in used]
        if not options: continue
        strength, j = max(options)
        # One character or brief generic overlap must not pass.
        if strength >= 86 and (len(ta[i]) >= 4 or ta[i] == tb[j]):
            used.add(j)
            matches.append((i, j, strength / 100.0))
    if not matches: return 0.0
    cov_a = sum(wa[i]*quality for i,_,quality in matches) / sum(wa)
    cov_b = sum(wb[j]*quality for _,j,quality in matches) / sum(wb)
    harmonic = 2*cov_a*cov_b/(cov_a+cov_b) if cov_a+cov_b else 0
    # Incomplete/longer clinic names still match when distinctive tokens agree;
    # unrelated extra person/place names reduce coverage, not increase it.
    full_ratio = fuzz.ratio(' '.join(ta), ' '.join(tb))/100.0
    score = 100.0*(0.68*harmonic + 0.22*min(cov_a,cov_b) + 0.10*full_ratio)
    if min(cov_a, cov_b) < .44: return min(69.0, round(score, 2))
    # A shorter saved canonical name may omit the person's title/surname.
    # Require >=2 matching distinctive tokens and near-complete coverage
    # of one side before allowing that legitimate shortened-name match.
    if len(matches) >= 2 and max(cov_a, cov_b) >= .94 and min(cov_a, cov_b) >= .47:
        score += 26.0
    return round(min(100.0, score), 2)


def source_fingerprint(rows, canonical_rows, identity_rows):
    h=hashlib.sha256(f'{ALGORITHM_VERSION}|{MIN_SCORE}'.encode())
    for r in rows:
        h.update(json.dumps([r.get(k) for k in ('customer_row_id','CustomerHKey','CustomerH','CatH','TafzilS','CustomerS','CatS','MatchStatus')],ensure_ascii=False,default=str).encode());h.update(b'\n')
    for r in canonical_rows:
        h.update(json.dumps([r['canonical_customer_id'],r['canonical_name']],ensure_ascii=False,default=str).encode());h.update(b'\n')
    for r in identity_rows:
        h.update(f"{r['customer_row_id']}:{r['canonical_customer_id']}\n".encode())
    return h.hexdigest()


def generate(rows, canonical_rows=None, identity_rows=None, min_score=MIN_SCORE):
    """Produce all qualified row pairs, without top-K; ignore common index terms."""
    canonical_rows=canonical_rows or [];identity_rows=identity_rows or []
    row_by_id={int(r['customer_row_id']):r for r in rows}
    group_by_row={int(r['customer_row_id']):int(r['canonical_customer_id']) for r in identity_rows}
    members=defaultdict(list)
    for rid,cid in group_by_row.items():
        if rid in row_by_id: members[cid].append(rid)
    representative={cid:min(m) for cid,m in members.items()}
    # Exclude an entire canonical group when ANY of its aliases is a generic
    # customer account. This avoids matching a generic identity by its suffix.
    excluded_groups=set()
    for row in rows:
        group=group_by_row.get(int(row['customer_row_id']), int(row['customer_row_id']))
        if any(is_generic_customer(name) for name in row_names(row)):
            excluded_groups.add(group)
    for row in canonical_rows:
        if is_generic_customer(row.get('canonical_name')):
            excluded_groups.add(int(row['canonical_customer_id']))
    entries=[];seen=set()
    def add(name,endpoint,is_canonical=False):
        if not name or endpoint not in row_by_id: return
        # Propose one actionable link PER canonical group pair, not hundreds of
        # redundant links between already-approved member rows. Still compare
        # every historic, Sepidar, and canonical alias in the group.
        group=group_by_row.get(endpoint,endpoint)
        if group in excluded_groups or is_generic_customer(name): return
        rep=representative.get(group, endpoint)
        value=str(name).strip(); key=(rep,normalize(value))
        if not value or key in seen: return
        tokens=significant_tokens(value)
        if not tokens:return
        seen.add(key)
        # Keep the actual source record owning the matching alias. Using the
        # group's minimum row ID hid Excel 6050 from the UI search. Canonical
        # names lack a source row, so only those use the group representative.
        entries.append((value, rep if is_canonical else endpoint, group, tokens, numeric_groups(value), is_canonical))
    for row in rows:
        rid=int(row['customer_row_id'])
        for name in row_names(row):add(name,rid)
    for row in canonical_rows:
        cid=int(row['canonical_customer_id'])
        if cid in representative:add(row['canonical_name'],representative[cid],True)
    freq=Counter()
    for _,_,_,tokens,_,_ in entries:freq.update(set(tokens))
    n=len(entries)
    token_index=defaultdict(list);gram_index=defaultdict(list)
    # Composite evidence: two distinctive words are often a customer identity.
    # Never discard a two-word combination just because each word alone is common.
    pair_index=defaultdict(list)
    exact_index=defaultdict(list)
    for idx,(_,_,_,tokens,_,_) in enumerate(entries):
        distinct_tokens=sorted(set(tokens))
        for token in distinct_tokens:token_index[token].append(idx)
        for pair in combinations(distinct_tokens, 2):
            pair_index[pair].append(idx)
        # Catch same identifying name despite different generic titles or prefixes.
        exact_index[(tuple(distinct_tokens), entries[idx][4])].append(idx)
        # Use character shingles solely as backup for spelling variants.
        for gram in {t[i:i+3] for t in tokens if len(t)>=5 for i in range(len(t)-2)}:
            gram_index[gram].append(idx)
    # Frequency thresholds prevent a huge expansion for short generic fragments;
    # this is NOT a limit on the number of proposals per customer.
    max_token_frequency=max(40,min(180,int(n*.012)))
    max_gram_frequency=max(30,min(90,int(n*.006)))
    selected_by_group={}
    for idx,(name,endpoint,group,tokens,numbers,is_canonical) in enumerate(entries):
        candidate_indices=set()
        distinct_tokens=sorted(set(tokens))
        # The old code could drop BOTH distinctive words whenever they were
        # individually frequent. Composite postings keep that true match.
        for pair in combinations(distinct_tokens, 2):
            candidate_indices.update(pair_index[pair])
        candidate_indices.update(exact_index[(tuple(distinct_tokens), numbers)])
        for tok in set(tokens):
            posting=token_index[tok]
            if len(posting)<=max_token_frequency:candidate_indices.update(posting)
        # Require at least two rare overlapping trigrams to consider a typo.
        gram_counts=Counter()
        grams={t[i:i+3] for t in tokens if len(t)>=5 for i in range(len(t)-2)}
        for gram in grams:
            posting=gram_index[gram]
            if len(posting)<=max_gram_frequency:
                for j in posting:
                    if j>idx:gram_counts[j]+=1
        candidate_indices.update(j for j,common in gram_counts.items() if common>=2)
        for j in candidate_indices:
            if j<=idx:continue
            other,other_endpoint,other_group,_,other_numbers,other_is_canonical=entries[j]
            if endpoint==other_endpoint or group==other_group or numbers!=other_numbers:continue
            pair=tuple(sorted((endpoint,other_endpoint)))
            group_pair=tuple(sorted((group,other_group)))
            score=conservative_score(name,other,freq,n)
            if score < min_score:
                continue
            # Pick the best real source-name evidence between canonical groups;
            # one proposal per group pair, with no arbitrary top-K restriction.
            # On equal scores prefer source records over a group representative
            # used only to attach a canonical alias.
            preference = int(not is_canonical) + int(not other_is_canonical)
            previous = selected_by_group.get(group_pair)
            if previous is None or (score, preference) > previous[:2]:
                selected_by_group[group_pair] = (score, preference, pair)
    return {entry[2]: entry[0] for entry in selected_by_group.values()}


def _quick_schema(conn):
    for table,cols in {'customer_join':('customer_row_id','CustomerH','CustomerS'),
                       'canonical_customer':('canonical_customer_id','canonical_name'),
                       'customer_identity':('customer_row_id','canonical_customer_id'),
                       'match_decision':('decision_id','source_row_id','candidate_row_id','fuzzy_score','decision','algorithm_version')}.items():
        found={r['name'] for r in conn.execute(f'PRAGMA table_info("{table}")')}
        if set(cols)-found: raise RuntimeError(f'{table}: missing columns {set(cols)-found}')


def auto_generate(conn, force=False):
    """Rebuild only Unresolved; preserve all Approved and Rejected decisions.

    Generate without write locks, backup database, then commit replacement in
    one transaction. Rejected canonical-group pairs cannot be re-proposed via
    different row endpoints. No new suggestions for generic customers.
    """
    _quick_schema(conn)
    rows=[dict(r) for r in conn.execute('SELECT * FROM customer_join ORDER BY customer_row_id')]
    canonical_rows=[dict(r) for r in conn.execute('SELECT canonical_customer_id,canonical_name FROM canonical_customer ORDER BY canonical_customer_id')]
    identity_rows=[dict(r) for r in conn.execute('SELECT customer_row_id,canonical_customer_id FROM customer_identity ORDER BY customer_row_id')]
    fingerprint=source_fingerprint(rows,canonical_rows,identity_rows)
    state_path=database_path().parent/'matching_generation_state.json'
    try:state=json.loads(state_path.read_text(encoding='utf-8')) if state_path.is_file() else {}
    except (OSError,ValueError):state={}
    # Old Rejected decisions are intentional review outcomes, not stale data.
    stale=conn.execute("SELECT 1 FROM match_decision WHERE (decision IS NULL OR decision='Unresolved') AND (algorithm_version IS NULL OR algorithm_version!=?) LIMIT 1",(ALGORITHM_VERSION,)).fetchone()
    if not force and state.get('fingerprint')==fingerprint and not stale:
        return {'changed':False,'new':0,'removed':0}
    proposals=generate(rows,canonical_rows,identity_rows)
    # A backup happens BEFORE destructive changes. Keep this even if it costs
    # time; manual decisions and canonical customer data are irreplaceable.
    backup_path=backup(conn,'before_fuzzy_v9_keep_reviewed')
    # A Rejected decision blocks the entire canonical-group pair, not just its
    # original source-row endpoints. Otherwise fresh evidence could re-suggest
    # the same two identities on a later refresh.
    identity={int(r['customer_row_id']):int(r['canonical_customer_id']) for r in identity_rows}
    def group_pair(a,b):
        return tuple(sorted((identity.get(a,a),identity.get(b,b))))
    try:
        conn.execute('BEGIN IMMEDIATE')
        reviewed={(min(int(r[0]),int(r[1])),max(int(r[0]),int(r[1])))
                  for r in conn.execute("SELECT source_row_id,candidate_row_id FROM match_decision WHERE decision IN ('Approved','Rejected')")}
        rejected_groups={group_pair(int(r[0]),int(r[1]))
                         for r in conn.execute("SELECT source_row_id,candidate_row_id FROM match_decision WHERE decision='Rejected'")}
        removed=conn.execute("DELETE FROM match_decision WHERE decision IS NULL OR decision='Unresolved'").rowcount
        new=[(a,b,score,ALGORITHM_VERSION) for (a,b),score in proposals.items()
             if (min(a,b),max(a,b)) not in reviewed and group_pair(a,b) not in rejected_groups]
        conn.executemany("INSERT OR IGNORE INTO match_decision(source_row_id,candidate_row_id,fuzzy_score,decision,algorithm_version) VALUES(?,?,?,'Unresolved',?)",new)
        conn.commit()
    except Exception:
        conn.rollback();raise
    tmp=state_path.with_suffix('.tmp')
    tmp.write_text(json.dumps({'fingerprint':fingerprint,'algorithm_version':ALGORITHM_VERSION,'updated_at':datetime.now().isoformat(),'generated':len(proposals),'removed':removed},ensure_ascii=False,indent=2),encoding='utf-8')
    os.replace(tmp,state_path)
    return {'changed':True,'generated':len(proposals),'new':len(new),'removed':removed,'backup':str(backup_path)}


if __name__=='__main__':
    with connect(readonly=True) as conn:
        _quick_schema(conn)
        rows=[dict(r) for r in conn.execute('SELECT * FROM customer_join')]
        can=[dict(r) for r in conn.execute('SELECT canonical_customer_id,canonical_name FROM canonical_customer')]
        ids=[dict(r) for r in conn.execute('SELECT customer_row_id,canonical_customer_id FROM customer_identity')]
        print('PREVIEW ONLY:',len(generate(rows,can,ids)),'pairs')
