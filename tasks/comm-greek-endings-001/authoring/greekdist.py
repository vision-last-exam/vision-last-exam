from pathlib import Path as P
import json,bisect
def diffs(a,g):
    assert set(a)==set(g)and len(a)==len(set(a))==len(g)
    z=[g.index(x) for x in a]
    flips=[(a[i],a[j])for i in range(len(a)) for j in range(i+1,len(a))if z[i]>z[j]]
    t=[];bad=[]
    for i,k in enumerate(z):
        p=bisect.bisect_left(t,k)
        if p==len(t):t.append(k)
        else:t[p]=k
        if i and z[i-1]>k:bad.append((a[i-1],a[i]))
    return len(z)-len(t),len(flips),bad
