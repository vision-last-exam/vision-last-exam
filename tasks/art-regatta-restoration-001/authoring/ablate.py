from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'solution'))
from solve import observations,physical,optimize
from itertools import product
from search import fits
raw,d,p=observations(sys.argv[1])
signs=[1 if row[0,0]>0 else -1 for row in d]
w=physical(raw,signs)
print('solutions',optimize(w,p))
print('all orientations')
alts=[]
for ss in product((-1,1),repeat=5):
    r=physical(raw,ss)
    alts.extend((sum(x for x,y in h),tuple(h[1:])) for h in fits(r,p))
print(len(alts),len(set(alts)),sorted(set(alts))[:3],sum(x[0]==min(alts)[0] for x in alts))
print('remove columns')
for i in range(5):
    c=tuple(j for j in range(5) if i!=j)
    h=list(fits(w,p,c))
    print(c,len(h),min((sum(a for a,b in line),line) for line in h))
print('first4')
for i in range(1,5):
  print(len(list(fits(w,p,(0,i)))))
print('erase indicated main entries')
unk=[3,11,14,19,22]
possible=[]
for vals in product('FC',repeat=len(unk)):
    xo=[row[:] for row in raw]
    for j,v in zip(unk,vals):xo[3][j]=v
    if xo[3].count('F')!=12:continue
    scenarios=list(fits(physical(xo,signs),p))
    if scenarios: print(vals,scenarios)
    possible.extend(scenarios)
print(len(possible))

# All ten pairs are constrained simultaneously, without any triples or larger groups.
from itertools import combinations
from collections import Counter
from search import programs
choices=programs(w)
pairs={}
for i,j in combinations(range(5),2):
    required=Counter((row[i],row[j]) for row in p)
    pairs[i,j]={(u,v) for u,aa in choices[i] for v,bb in choices[j]
                 if Counter(zip(aa,bb))==required}

def pair_only(seq):
    k=len(seq)
    if k==5:
        yield seq
        return
    for choice,_ in choices[k]:
        if all((prev,choice) in pairs[j,k] for j,prev in enumerate(seq)):
            yield from pair_only(seq+[choice])

all_pairs=sorted((sum(a for a,b in line),line) for line in pair_only([]))
print('joint pair-only fits',len(all_pairs),'cheapest',all_pairs[:3])
for width in [3,4]:
    layouts=[]
    for cost,plan in all_pairs:
        stream=list(zip(*(dict(v)[k] for v,k in zip(choices,plan))))
        def project(group,rows):
            return Counter(tuple(row[h] for h in group) for row in rows)
        if all(project(group,p)==project(group,stream) for group in combinations(range(5),width)):
            layouts.append((cost,plan))
    print('joint subsets',width,len(layouts),layouts[:2])
