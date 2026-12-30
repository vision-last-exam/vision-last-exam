"""Post-freeze cross-check of inventory shares, editorial repairs and the separate GRI index.
python ledger.py TASK_ROOT LABELS_JSON BEFORE_JSON [SUBMISSION]
The optional contemporary index is a check on folio and value only, not proof
of manuscript position, reading order or the grouping of a split posting.
"""
from pathlib import Path
import csv,json,re,hashlib,sys
from collections import defaultdict,Counter
from decimal import Decimal as D
base,index,old=map(Path,sys.argv[1:4])
def load(f):return json.loads(f.read_text())
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
assert digest(index)=='93de80443d6af9ec7bdcc66d1f47e5785d4a9599f9b3c643e99b7b1bacc1f68e'
assert digest(old)=='28bb572df5cf691c047fe24709a2e7c390d90824a918f5c36597bb19b4bde36a'
lookup=defaultdict(list)
for row in load(index):
    if row[1]:lookup[int(re.match(r'^\d+',row[1]).group())].append(row)
book={};shares={}
for line in (base/'solution/stock.txt').read_text().splitlines():
    if not line.strip() or line.startswith('#'):continue
    page,num,*cells=line.split()
    for i,u in enumerate(cells,int(num)):
        if u=='-':continue
        if u!='*':
            heading=i;folio,amount,*_=u.split(':');shares[i]=(int(page),int(folio),int(D(amount)*100))
        assert i not in book;book[i]=heading
def rows(a):
    for page,panel,lots in a['postings']:
        for pos,(cents,*items) in enumerate(lots,1):yield (page,panel,pos),(cents,tuple(items))
truth=dict(rows(load(base/'tests/gt.json')))
first=dict(rows(load(old)))
def audit(data):
    counts=Counter();notes=[];flat=[];bad_shares=[];collisions=[];seen=set();tot=0
    for k,(money,ids) in data.items():
        tot+=money;flat.extend(ids);keys={book[i] for i in ids if i in book}
        if len(keys) and seen & keys:collisions.append(k)
        seen.update(keys)
        qty=sum(shares[j][2] for j in keys)
        if qty!=money or any(n not in book for n in ids):bad_shares.append((k,ids,money,qty))
        docs=[lookup[i][0] for i in ids if len(lookup[i])==1]
        location=all(x[9]==str(k[0]) for x in docs)
        value=all(x[8] for x in docs) and sum(int(D(x[8])*100) for x in docs)==money
        status='missing' if len(docs)!=len(ids) else ('agree' if value and location else 'both' if not value and not location else 'page' if not location else 'amount')
        counts[status]+=1
        if status!='agree':notes.append([k,ids,status])
    return dict(total=tot,records=len(data),stocks=len(flat),distinct=len(set(flat)),unmatched_register_ids=sorted(book.keys()-set(flat)),
        editorial_index_counts=counts,exception_log=notes,amount_conflicts=bad_shares,reused_postings=collisions)
x=audit(truth)
events=[]
for k in sorted(set(first)|set(truth)):
    if first.get(k)!=truth.get(k):events.append((k,first.get(k),truth.get(k)))
output=dict(original_reading_changes=events,checked=x)
if len(sys.argv)>4:
    entered=dict(rows(load(Path(sys.argv[4]))))
    z=audit(entered);errors=[]
    # Diagnose group / panel and amount differences without treating a
    # shifted rank caused by one omission as evidence of many distinct errors.
    def byitem(groups):
        return {id:(key[0],key[1],qt,tuple(w)) for key,(qt,w) in groups.items() for id in w}
    locked=byitem(truth);attempt=byitem(entered)
    for key in sorted(locked.keys()|attempt.keys()):
        if locked.get(key)!=attempt.get(key):errors.append((key,locked.get(key),attempt.get(key)))
    output.update(submitted=z,inventory_disagreements=errors,without_rank_hit=len(set(locked.items())&set(attempt.items())))
print(json.dumps(output,indent=2))
