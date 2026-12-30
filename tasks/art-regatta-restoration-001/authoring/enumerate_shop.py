"""Independent exhaustive maintenance optimization from the physical build record.

No solution imports. Rotate the literal station lists one tooth at a time
and form complete display words under all 48^4 collar / clutch selections.
"""
import sys,json
from pathlib import Path
from itertools import product
import numpy as np

def variants(row):
    versions=[]
    for k in range(24):
        for sign in (-1,1):
            table=row[:]
            stream=[]
            for _ in range(24):
                stream.append(table[0])
                if sign>0:
                    table.insert(0,table.pop())
                else:
                    table.append(table.pop(0))
            versions.append(stream)
        row.insert(0,row.pop())
    return np.asarray(versions,dtype=np.uint8)

def decode(indices):
    return [[int(q)//2,2*(int(q)%2)-1] for q in indices]

def enumerate_shop(book):
    hull,pav,aft,mid,fore=[variants(w['stations'][:]) for w in book['carriers']]
    fixed=16*hull[1]
    # The printed fleet contains no duplicates. Number of its designs missing
    # equals 24 minus the number of distinct requested designs actually shown.
    wanted=np.zeros(32,dtype=np.uint8)
    assert len(set(book['suite']))==24
    wanted[book['suite']]=1
    suffix=4*aft[:,None,None,:]+2*mid[None,:,None,:]+fore[None,None,:,:]
    costs=np.arange(48)//2
    subtotal=costs[:,None,None]+costs[None,:,None]+costs[None,None,:]
    exact=[]
    top=[]
    hist=np.zeros(25,dtype=np.int64)
    for i in range(48):
        plays=np.sort(suffix+(8*pav[i]+fixed),axis=-1)
        ok=wanted[plays]
        ok[:,:,:,1:]*=plays[:,:,:,1:]!=plays[:,:,:,:-1]
        lost=24-ok.sum(axis=3,dtype=np.int16)
        hist+=np.bincount(lost.ravel(),minlength=25)
        for a,b,c in zip(*np.where(lost==0)):
            exact.append((int(i//2+subtotal[a,b,c]),decode((i,a,b,c))))
        loss=lost.copy()
        loss[loss==0]=25
        least=loss.min()
        k=np.argmin(np.where(loss==least,subtotal,999))
        a,b,c=np.unravel_index(k,loss.shape)
        top.append((int(least),int(i//2+subtotal[a,b,c]),decode((i,a,b,c)),
                    plays[a,b,c].tolist()))
    print('display deficit distribution',hist.tolist())
    assert sum(hist)==48**4
    print('all exact restorations sorted by setup work',sorted(exact))
    print('fewest missing, then cheapest incomplete',min(top))
    assert len([r for r in exact if r[0]==min(exact)[0]])==1
    return {'settings':min(exact)[1]}

if __name__=='__main__':
    result=enumerate_shop(json.loads(Path(sys.argv[1]).read_text()))
    if len(sys.argv)>2:
        assert result==json.loads(Path(sys.argv[2]).read_text())
        print('Verified the grading key.')
