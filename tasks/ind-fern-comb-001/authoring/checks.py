"""Independent record check, reconstruction ablations and nearest rival."""
from pathlib import Path
import itertools as it
import sys,json
import numpy as np
from scipy.io import wavfile
from scipy.signal import find_peaks

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'solution'))
from infer import relief, stems, transitions, decompose, signed, candidates
from read import picture

def crosscheck(doc):
    # Independently union the discrete supports along integer displacements,
    # converting a change to its time on a pair of opposing half cycles.
    board=np.zeros((40,28),bool)
    for j,tag in enumerate(doc['layout']):
        tile=np.zeros((5,28),bool)
        for x,y in doc['plates'][abs(tag)-1]:
            tile[y,x]=True
        board[5*j:5*j+5]=tile if tag>0 else np.rot90(tile,2)
    records=[]
    for i,(_,_,tips) in enumerate(doc['head']):
        for arc in range(6):
            walk=range(5,-6,-1) if arc%2==0 else range(-5,6)
            last=None
            for d in walk:
                status=any(0<=x-d<28 and board[y,x-d] for x,y,q in tips)
                if last is not None and status!=last:
                    pos=walk.index(d)-(.54 if status else .46)
                    when=np.arcsin((pos-5)/5)/np.pi+.5
                    records.append([int(np.rint((9+.4*(arc+when))*24000)),i,int(not status)])
                last=status
    assert sorted(records)==doc['contacts']
    print('independent travel check',len(records))

def block(ids):
    return np.array([np.array(p)+np.array(s)*8 for p in it.permutations(ids)
                     for s in it.product(range(2),repeat=4)])

def enumerate_all(T,target):
    # Split 4+4 to keep memory modest. Include every permutation and orientation.
    rank=[]
    true_count,binary_match,searched=0,0,0
    target=target.ravel()
    for left in it.combinations(range(8),4):
        A=block(left)
        B=block(sorted(set(range(8))-set(left)))
        a=sum(T[k,A[:,k],A[:,k+1]] for k in range(3))
        b=sum(T[k+4,B[:,k],B[:,k+1]] for k in range(3))
        S=a[:,None,:]+b[None,:,:]+T[3,A[:,None,3],B[None,:,0]]
        searched+=len(A)*len(B)
        binary_match+=int(((S>0)==(target>0)).all(-1).sum())
        gap=S-target
        err=np.sum(gap*gap,axis=-1)
        true_count+=int((err==0).sum())
        n=np.unravel_index(np.argpartition(err.ravel(),2)[:2],err.shape)
        for i,j in zip(*n):
            rank.append((int(err[i,j]),signed(list(A[i])+list(B[j])),gap[i,j].tolist()))
    print('searched',searched,'exact',true_count,'attack presence only',binary_match)
    for s,p,g in sorted(rank)[:3]:
        print('nearest',p,'SSE',s,'nonzero',np.count_nonzero(g),'L1',np.abs(g).sum(),'gap',g)

def brightness(root,plates):
    # Frontal-like intensity threshold, oracle polarity and threshold.
    im=picture(root,'west')
    u=666+40*(np.arange(28)-13.5)*np.cos(np.radians(32))
    v=1096+40*(6.4*(np.arange(8)[:,None]-3.5)+2-np.arange(5))
    brightness=sum(im[v.astype(int)[:,:,None]+j,u.astype(int)+i].mean(-1)
                   for i in range(-11,12,2) for j in range(-11,12,2))/144
    losses=np.array([np.count_nonzero((brightness<t)!=plates) for t in np.unique(brightness)])
    print('brightness best errors',min(losses.min(),plates.size-losses.max()))

def check(root,log):
    doc=json.loads(log.read_text())
    crosscheck(doc)
    plates=relief(root)
    arms=stems(root)
    assert set(map(tuple,np.argwhere(plates)))=={(i,y,x) for i,p in enumerate(doc['plates']) for x,y in p}
    assert set(arms)=={(i,x,y) for i,g in enumerate(doc['head']) for x,y,q in g[2]}
    print('verified recovered heights, tips',plates.sum(),len(arms))
    for shift in [(1,0),(0,1),(-1,0),(0,-1)]:
        print('shift',shift,'height errors',int(np.sum(relief(root,shift)!=plates)),
              'group changes',sum(a!=b for a,b in zip(arms,stems(root,shift))))
    print('face only')
    mono=stems(root,angles=(0,))
    print('wrong links',sum(a!=b for a,b in zip(arms,mono)))
    hubs=np.array([(x,y) for y in np.arange(4.5,35,5) for x in [1.5,6.5,11.5,15.5,20.5,25.5]])
    nearest=[(int(np.argmin(np.sum((hubs-(x,y))**2,axis=1))),x,y) for i,x,y in arms]
    print('nearest hub wrong',sum(a!=b for a,b in zip(arms,nearest)))
    brightness(root,plates)
    C=decompose(root,5)
    print('counts',C.tolist())
    print('nearest supports model',candidates(transitions(plates,nearest,5,-1),C))
    T=transitions(plates,arms,5,-1)
    assert candidates(T,C)==[doc['layout']]
    print('independent finger model',candidates(transitions(plates,arms,5,-1,unlink=True),C))
    print('wrong drive',candidates(transitions(plates,arms,radius=5,direction=1),C))
    print('rotation plus reversed drive',candidates(transitions(plates,[(41-i,27-x,39-y) for i,x,y in arms],radius=5,direction=1),C))
    fs,y=wavfile.read(root/'rail.wav')
    y=y[9*fs:].astype(float)
    peak=len(find_peaks(abs(y),height=np.max(abs(y))*.15,distance=fs*.007)[0])
    freq=np.fft.rfftfreq(len(y),1/fs)[1:][np.argmax(abs(np.fft.rfft(y)[1:]))]
    print('peak count',peak,'actual',len(doc['contacts']),'FFT strongest',freq)
    enumerate_all(T,C)

if __name__=='__main__':
    check(Path(sys.argv[1]),Path(sys.argv[2]))
