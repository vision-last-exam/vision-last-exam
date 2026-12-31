"""Rebuild the simulated loss. Cross-check the entire completion family in reverse."""
from pathlib import Path
from collections import Counter
from functools import lru_cache
import json, random, sys

base = Path(__file__).resolve().parent
task = base.parent
text = (task/'instruction.md').read_text()
blocks = text.split('\n\n')
def block(tag):
    return next(blocks[i+1] for i,b in enumerate(blocks) if b.startswith(tag))
def table(tag):
    return [list(map(int,r.split())) for r in block(tag).splitlines()]

key = table('Key (panel')
queries = table('Queries (157')
tokens = block('Damaged log').split()
gold = json.loads((task/'tests/gt.json').read_text())['gaps']
readings = json.loads((base/'reference.json').read_text())['readings']

if '--sources' in sys.argv:
    from accounts import generate
    imgs,ex,q,original = generate()
    assert [list(a) for a in ex] == key
    assert [list(row[:-1]) for row in q] == queries
    assert [row[-1] for row in q] == readings
    print('Source sample and polygon join reproduced',len(key)+len(q),'records')

assert len(tokens)==len(queries)==len(readings)==157
assert len(key)==len(set(row[-1]for row in key))==33
assert set(readings)<=set(row[-1]for row in key)
# Group by panel and physical midpoint. Stable sort keeps printed order on ties.
regions = {(p,h):[] for p in (1,2) for h in (0,1)}
for i,(p,x,y,X,Y) in enumerate(queries):
    regions[p,(x+X)/2>={1:5419.5,2:4017.5}[p]].append((y,x,i))
queues = [tuple(readings[i] for y,x,i in sorted(l)) for l in regions.values()]
tags = [j for j,q in enumerate(queues) for value in q]
random.Random((base/'merge-seed.txt').read_text().strip()).shuffle(tags)
its = list(map(iter,queues))
full = [next(its[j]) for j in tags]
assert tokens == ['?' if i%4==0 else str(v) for i,v in enumerate(full,1)]
missing = [i for i,x in enumerate(tokens) if x=='?']

@lru_cache(None)
def complete(tails):
    i = sum(map(len,tails))-1
    if i<0:
        return {():1}
    found = Counter()
    for j,q in enumerate(tails):
        if q and tokens[i] in ('?',str(q[-1])):
            reduced = list(tails)
            reduced[j] = q[:-1]
            extension = (q[-1],) if tokens[i]=='?' else ()
            for prefix,n in complete(tuple(reduced)).items():
                found[prefix+extension] += n
    return found

counts = complete(tuple(queues))
assert tuple(full[i] for i in missing) in counts
assert [sorted(set(v)) for v in zip(*counts)]==gold
from recover import solve
out = solve(readings)
assert out['gaps']==gold and sum(counts.values())==out['histories']
for j,row in enumerate(out['witnesses']):
    assert row=={v:sum(n for fill,n in counts.items() if fill[j]==v) for v in gold[j]}
print(dict(histories=sum(counts.values()),completions=len(counts),sets=len(gold),values=sum(map(len,gold))))
