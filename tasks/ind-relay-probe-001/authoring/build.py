"""Build four original diagnostic exercises. No external data or remote calls."""
from pathlib import Path
from itertools import combinations, product, permutations
from functools import cache
import argparse,json,random
NAMES="ABCDEFGHJKLMNP"
R=range(len(NAMES))
FAULTS=[(i,u,j,v) for i,j in combinations(R,2) for u,v in product([0,1], repeat=2)]
ALL=(1<<len(FAULTS))-1
PAIRS=list(combinations(range(4),2))
WANT=[(2,3),(3,3),(2,4),(3,4)]

@cache
def graph(h,w):
    def node(i,j):return 0 if j==0 else 1 if j==w else 2+i*(w-1)+j-1
    return [(node(i,j),node(i,j+1)) for i in range(h) for j in range(w)]+[(node(i,j),node(i+1,j)) for i in range(h-1) for j in range(1,w)]

def energize(shape,tagmap,bits):
    """Bit k of a node signal is reachability assuming the kth fault pair."""
    signals={0:ALL}
    for i in range(2+shape[0]*(shape[1]-1)):
        old=signals.copy()
        for (a,b),tag in zip(graph(*shape),tagmap):
            if tag=='.':continue
            closed=ALL if tag=='-' else bits[tag[-1]]^(ALL if tag.startswith('!') else 0)
            signals[a]=signals.get(a,0)|(signals.get(b,0)&closed)
            signals[b]=signals.get(b,0)|(signals[a]&closed)
        if signals==old:break
    return signals.get(1,0)

BITMASKS=[tuple(sum(1<<k for k,(i,u,j,v) in enumerate(FAULTS) if (u if p==i else v if p==j else value)) for value in (0,1)) for p in R]
def outputs(board,commands):
    bits={name:BITMASKS[p][int(commands[p])] for p,name in enumerate(NAMES)}
    return [energize(s,wire,bits) for s,wire in board]

def groups(data,pair):
    return [(data[pair[0]]^(ALL if not a else 0))&(data[pair[1]]^(ALL if not b else 0)) for a,b in product((0,1),repeat=2)]

def make_board(rng):
    types=WANT[:];rng.shuffle(types)
    panel=[]
    for h,w in types:
        # Branches, direct bypasses, missing links. Avoid duplicated letters per lamp.
        n=len(graph(h,w))
        blanks={(2,3):(0,0),(2,4):(1,0),(3,3):(1,1),(3,4):(2,2)}
        cp,missing=blanks[(h,w)]
        no=rng.sample(range(w*h,n),missing)
        bypass=rng.sample(range(w*h),cp)
        labels=rng.sample(NAMES,n-len(no)-len(bypass))
        nc=rng.sample(labels,len(labels)//2)
        it=iter(('!' if k in nc else '')+k for k in labels)
        fields=['.' if i in no else '-' if i in bypass else next(it) for i in range(n)]
        panel.append([(h,w),fields])
    return panel


# A momentary command only writes the selected bits.
def apply(s,p):
    return ''.join(b if b!='.' else a for a,b in zip(s,p))

def make(seed,count,greedy_fail=False):
    rng=random.Random(seed)
    for attempt in range(200):
        panel=make_board(rng)
        known=[(''.join(rng.choice('01') for _ in R),rng.choice(PAIRS)) for _ in range(170)]
        @cache
        def results(s):return outputs(panel,s)
        for x,p in known:results(x)
        for _ in range(3000):
            hist=rng.sample(known,5)
            if len({p for x,p in hist})<4 or len(set(sum([p for x,p in hist],())))<4:continue
            true=1<<rng.randrange(len(FAULTS))
            ev=[next(g for g in groups(results(x),p) if g&true) for x,p in hist]
            def count_matches(ignore):
                v=ALL
                for i,mask in enumerate(ev):
                    if i!=ignore:v &= mask
                return v
            # Each observation must eliminate some otherwise valid hypotheses.
            hp=count_matches(-1)
            if hp.bit_count()!=count:continue
            ablation=[count_matches(i).bit_count() for i in range(5)]
            if min(ablation)<=count:continue
            def split(s,pair):
                bits=results(s)
                return [hp&g for g in groups(bits,pair)]
            # A patch must reproduce its seed command when applied to H05.
            # Retained positions then create order-dependent probe effects.
            pool=[]
            base=hist[-1][0]
            for x,_ in known:
                if any(x==a for a,_ in hist):continue
                options=[(sum(bool(g) for g in split(x,p)),rng.random(),p) for p in PAIRS]
                n,_,p=max(options)
                if n<2:continue
                patch=''.join('.' if a==b and rng.random()<0.75 else b for a,b in zip(base,x))
                if patch.count('.')>=2:pool.append((patch,p))
            if len(pool)<12:continue
            for _ in range(15):
                menu=rng.sample(pool,12)
                @cache
                def go(s,i):
                    patch,pair=menu[i-1]
                    a=apply(s,patch)
                    return a,split(a,pair)
                def wins(p,groups):
                    return all((p&g).bit_count()<=1 for g in groups)
                ids=range(1,13)
                plans={}
                scores=[]
                for i in ids:
                    a,partition=go(base,i)
                    scores.append(sum(p.bit_count()**2 for p in partition))
                    if any(p.bit_count()>4 for p in partition):continue
                    plan={}
                    for label,p in zip(('00','01','10','11'),partition):
                        choices=[j for j in ids if j!=i and wins(p,go(a,j)[1])]
                        if not choices:break
                        plan[label]={'size':p.bit_count(),'next':0 if p.bit_count()<=1 else min(choices)}
                    if len(plan)==4:plans[i]=plan
                if len(plans)!=1:continue
                i,branches=next(iter(plans.items()))
                if len({p['next'] for p in branches.values()}-{0})<3:continue
                if greedy_fail and scores[i-1]==min(scores):continue
                # Require a collision when commands are incorrectly reset.
                if all(wins(p,go(base,b['next'])[1]) for p,b in zip(go(base,i)[1],branches.values()) if b['next']):continue
                def fixed(seq):
                    s=base
                    # Only unresolved equivalence classes need further tests.
                    pools=[hp]
                    for j in seq:
                        s,partition=go(s,j)
                        pools=[g&p for g in partition for p in pools if (g&p).bit_count()>1]
                    return not pools
                if any(fixed(seq) for seq in permutations(ids,2)):continue
                triples=[list(seq) for seq in permutations(ids,3) if fixed(seq)]
                if not triples or sorted(triples[0])==triples[0]:continue
                patches=[]
                old='0'*14
                for x,p in hist:
                    patches.append(''.join('.' if a==b and rng.random()<0.88 else b for a,b in zip(old,x)))
                    old=x
                return dict(wires=panel,patches=patches+[x for x,p in menu],
                    meter=[''.join(('1' if results(x)[k]&true else '0') if k in p else '.' for k in range(4)) for x,p in hist]+[''.join('?' if k in p else '.' for k in range(4)) for x,p in menu],
                    answer=dict(candidates=count,first=i,branches=branches,fixed=triples[0]), ablation=ablation, scores=scores, triples=len(triples),attempt=attempt)
    raise ValueError(count)
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path,help='scratch directory for boards and answers')
    output=parser.parse_args().output
    output.mkdir(parents=True,exist_ok=True)
    boards={}
    for i,(seed,n) in enumerate([(38507,8),(84312,9),(180,9),(61697,8)],1):
        b=make(seed,n,i==4)
        print(i,b['answer'],b['scores'],b['attempt'],flush=True)
        boards['P'+str(i)]=b
    (output/'boards.json').write_text(json.dumps(boards,indent=2)+'\n')
    (output/'answer.json').write_text(json.dumps({k:v['answer'] for k,v in boards.items()},indent=2)+'\n')
