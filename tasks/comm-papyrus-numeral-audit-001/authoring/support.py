"""Map each admissible value to the photographic queries that can supply it."""
from recover import *
from functools import lru_cache

@lru_cache(None)
def suffix(state, idx):
    if idx==len(LOG):
        return int(state==END)
    return sum(suffix(nxt,idx+1) for v,nxt in transitions(state,LOG[idx],ref))

ref=json.loads((HERE/'reference.json').read_text())['readings']
def compute():
    result=[]
    forward={START:1}
    for t,token in enumerate(LOG):
        new=Counter()
        counts=Counter()
        for pos,ways in forward.items():
            for value,nxt in transitions(pos,token,ref):
                k=next(i for i in range(4) if pos[i]!=nxt[i])
                q=LANES[k][pos[k]]
                n=suffix(nxt,t+1)
                if n:
                    new[nxt]+=ways
                    counts[q]+=ways*n
        if not token:
            result.append(dict(position=t+1,sources=[dict(query=q+1,panel=Q[q][0],value=ref[q],paths=n)
                                                       for q,n in sorted(counts.items())]))
        forward=new
    assert all(sum(x['paths'] for x in row['sources'])==forward[END] for row in result)
    assert [sorted(set(x['value'] for x in row['sources'])) for row in result]==solve(ref)['gaps']
    return result

if __name__=='__main__':
    print(json.dumps(compute()))
