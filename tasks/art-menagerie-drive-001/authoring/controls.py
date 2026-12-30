"""Disjoint rehearsal diagnostics. Run with the solution directory available."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'solution'))
from read import *

def result(x):
    u=np.abs(x)
    return int(u.max()),(np.where(u==u.max())[0]+1).tolist()

def controls(path):
    root=Path(path)
    data=json.loads((root/'ledger.json').read_text())
    old,new,H,W=decode(root/'rehearsal.mp4')
    old_key=[tuple(v[:2]) for v in data['old']]
    new_key=[tuple(v[:2]) for v in data['new']]
    x=np.array([new_key.index(k) for k in old_key])
    print('actual film',result(np.diff((W[x]+2)@H)))
    assert (np.diff((W[x]+2)@H)==data['effort']).all()
    assert np.array_equal(H,[v[2] for v in data['old']])
    assert np.array_equal(W,[v[2] for v in data['new']])
    print('position only',result(np.diff((W+2)@H)))
    print('no counterweights, replace with mean',result(np.diff((W*0+5)@H)))
    print('no performance, stationary',result(np.zeros(8)))
    sim=sum(norm(features(old,i))@norm(features(new,i)).T for i in (0,1))
    nearest=linear_sum_assignment(-sim)[1]
    print('Appearance assignment',sum(x==nearest),'/ 1024',result(np.diff((2+W[nearest])@H)))
    # The same single-cam images, but both sets of animal faces obscured.
    # Interchanging two species over all props leaves prop evidence unchanged.
    for i in (0,1):
        vals=[]
        for a in range(32):
            for b in range(a):
                key=np.array(old_key)
                key[:,i]=np.where(key[:,i]==a,b,np.where(key[:,i]==b,a,key[:,i]))
                new_index={k:j for j,k in enumerate(new_key)}
                ix=np.array([new_index[tuple(k)] for k in key])
                vals.append(result(np.diff((W[ix]+2)@H)))
        print('lost category',i,'changed peak or strokes',sum(v!=result(data['effort']) for v in vals),'/496')
    # A particular stroke has one independent signed load contribution per
    # actor. Exact cycle success implies the guessed magnitude on at least
    # one specific stroke chosen in advance. The two tails give an upper bound.
    p=np.zeros(15)
    p[7]=.5
    p[:5]=.05
    p[-5:]=.05
    q=[1.]
    for j in range(1024):q=np.convolve(q,p)
    print('prior only bound',2*max(q))

if __name__=='__main__':
    controls(sys.argv[1])
