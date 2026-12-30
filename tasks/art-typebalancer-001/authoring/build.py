"""Make a physical ledger first. Invoke separately from rendering."""
import random,math,json,sys
from pathlib import Path
import numpy as np
from inventory import sets

def record(phase):
    provisional=sets()
    skip={18,34,104,118,223,242,437,612,613,619,620,624,632,646,697,698,778,783,784,801,806,811,830,906,929}
    pairs=[p for i,p in enumerate(provisional) if i not in skip]
    random.Random(63080361).shuffle(pairs)
    pilot=phase=='pilot'
    pairs=pairs[576:864] if pilot else pairs[:576]
    assert len(pairs)==(288 if pilot else 576)
    rng=random.Random(610031 if pilot else 610032)
    rng.shuffle(pairs)
    ncols=len(pairs)//36
    turn=rng.randrange(36)
    # number and angle count from the red datum towards screen down
    entries=[dict(old=t,brush=s,x=240+(j%ncols-(ncols-1)/2)*20,
                  pocket=j//ncols,rings=rng.randint(1,6))
             for j,(t,s) in enumerate(pairs)]
    rng.shuffle(entries)
    offset=rng.randrange(36)
    # Unbalance, g.mm, and first axial moment about center, g.mm^2
    force=np.zeros(2)
    moment=np.zeros(2)
    units=np.array([(math.cos(k*math.pi/18),math.sin(k*math.pi/18)) for k in range(36)])
    for e in entries:
        u=units[e['pocket']]*100*e['rings']
        force+=u
        moment+=(e['x']-240)*u
    # Exhaust the Cartesian product of the trim kits
    kit=[(0,0)]+[(i,m) for i in range(36) for m in range(2,101,2)]
    cart=np.array([units[i]*100*m for i,m in kit])
    cartR=np.array([units[(i+offset)%36]*100*m for i,m in kit])
    # |F|^2/2+2|M|^2/b^2 = squared-sum bearing load divided by speed^4
    ranked=[]
    for i,u in enumerate(cart):
        F=force+u+cartR
        M=moment+180*(cartR-u)
        ss=np.sum(F**2/2+2*(M/480)**2,axis=1)
        for j in np.argsort(ss)[:2]:
            ranked.append((float(ss[j]),*kit[i],*kit[j]))
    ranked.sort()
    assert ranked[1][0]-ranked[0][0]>1e-6
    return dict(entries=entries,front=turn,right_zero=offset,static=force.tolist(),couple=moment.tolist(),
                best=ranked[:2],kit=len(kit),cols=ncols)

if __name__=='__main__':
    path=Path(sys.argv[2])
    path.mkdir(exist_ok=True)
    data=record(sys.argv[1])
    (path/'ledger.json').write_text(json.dumps(data,ensure_ascii=False,indent=1)+'\n')
    _,i,m,j,n=data['best'][0]
    (path/'gt.json').write_text(json.dumps(dict(left=[i,m],right=[j,n]))+'\n')
