"""From movement and sound to branch transitions and certified installation."""
from pathlib import Path
from scipy.io import wavfile
from scipy.linalg import solve
import numpy as np
from read import relief,stems

def response(wave,fs,radius,cycles):
    rows=[]
    budget=np.zeros(round(fs*(.8*cycles+.18)))
    for k in range(radius-1,-radius-1,-1):
        for i in range(4):
            displacement=k+(.54 if i%2==0 else .46)
            f=np.arccos(displacement/radius)/(2*np.pi)
            v=np.zeros(len(budget))
            for cycle in range(cycles):
                for when,side in ((f,i),(1-f,i^1)):
                    n=round(fs*.8*(cycle+when))
                    v[n:n+wave.shape[1]]+=wave[side]
                    if i==0:
                        # Max events at this boundary across both spring types.
                        budget[max(n-180,0):n+wave.shape[1]+180]+=42
            rows.append(v)
    return np.stack(rows,axis=1),budget

def decompose(root,radius,delta=0,certify=True,cycles=3):
    fs,y=wavfile.read(root/'rail.wav')
    y=y.astype(float)
    wave=np.stack([y[round(fs*(c+s*.108)):round(fs*(c+s*.108))+round(.18*fs)]
                   for c in (1,2) for s in (-1,1)])
    A,budget=response(wave,fs,radius,cycles)
    test=y[9*fs+delta:9*fs+delta+len(A)]
    if certify:
        Q=solve(A.T@A,A.T,assume_a='pos',overwrite_b=False)
        # At most one switch per fork per boundary, 1/2 unit rounding error
        # per source waveform and 1/2 unit on the composite recording.
        bound=(np.abs(Q)@(.5*(1+budget))).max()
        fit=Q@test
        print('count certificate',bound,'error',abs(fit-fit.round()).max(),
              'max PCM residual',abs(A@fit.round()-test).max())
    else:
        fit=solve(A.T@A,A.T@test,assume_a='pos')
    return fit.round().astype(int).reshape(2*radius,4)

def transitions(plates,arms,radius,direction,unlink=False):
    # Compute a response for each adjacent pair of signed strips.
    # Each sprig is wholly on two adjacent strips.
    pieces=np.concatenate([plates,plates[:,::-1,::-1]])
    out=np.zeros((7,16,16,2*radius,4),dtype=np.int16)
    d=direction*np.arange(-radius,radius+1)
    for group in range(42):
        points=[(x,y) for i,x,y in arms if i==group]
        typ=2*(len(points)>=5)
        j=group//6
        flags=np.zeros((16,16,len(d)),bool)
        for x,y in points:
            u=x-d
            active=pieces[:,y%5,np.clip(u,0,27)]&((0<=u)&(u<28))
            assert y//5 in (j,j+1)
            flags|=active[:,None,:] if y//5==j else active[None,:,:]
            if unlink or (x,y)==points[-1]:
                edge=np.diff(flags.astype(np.int16),axis=-1)
                out[j,:,:,:,typ]+=edge>0
                out[j,:,:,:,typ+1]+=edge<0
                flags[:]=False
    return out.reshape(7,16,16,-1)

def signed(ids):
    return [int(i+1) if i<8 else int(7-i) for i in ids]

def candidates(T,target):
    # Nonnegative counts. Every overfull prefix is impossible.
    target=target.ravel()
    fields=np.flatnonzero(T.any(axis=(0,1,2)))
    if target[~T.any(axis=(0,1,2))].any():
        return []
    fields=fields[np.argsort(target[fields])]
    B=T[:,:,:,fields]
    target=target[fields]
    paths=np.arange(16)[:,None]
    sums=np.zeros((16,len(fields)),np.int16)
    for j in range(7):
        pa,op=np.nonzero((paths[:,:,None]%8!=np.arange(16)%8).all(axis=1))
        total=sums[pa]+B[j,paths[pa,-1],op]
        keep=(total<=target).all(axis=1)
        sums=total[keep]
        paths=np.column_stack([paths[pa[keep]],op[keep]])
        print('length',j+2,'viable prefixes',len(paths))
    return [signed(p) for p in paths[(sums==target).all(axis=1)]]

if __name__=='__main__':
    import sys,json
    root=Path(sys.argv[1])
    plates=relief(root)
    arms=stems(root)
    from film import survey
    ccw,radius,direction=survey(root)
    if not ccw:
        arms=[(41-i,27-x,39-y) for i,x,y in arms]
    counts=decompose(root,radius)
    T=transitions(plates,arms,radius,direction)
    valid=candidates(T,counts)
    print('inferred',valid)
    assert len(valid)==1
    (root/'answer.json').write_text(json.dumps({'strips':valid[0]})+'\n')
