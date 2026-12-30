"""Author-only diagnostics. For calibration labels, use the control manifest.
For the scored instance supply the disclosed, source-audited reading atlas."""
from pathlib import Path
import sys,json,numpy as np
import cv2
from balance import census,solve,infer,glyphs,read_atlas,cdist
from scipy.optimize import linear_sum_assignment
from make_atlas import build

def exp(p):
    data=json.loads((p/'ledger.json').read_text())
    n=data['cols'];e=data['entries']
    drift=data['front']
    fi=sorted(e,key=lambda t:((t['pocket']-drift)%36,t['x']))
    true={v['old']:j for j,v in enumerate(e)}
    matches=np.array([true[v['old']] for v in fi])
    actual=[v['rings'] for v in e]
    if n==8:
        labels=[''.join(x[k] for x in seq) for k,seq in [('old',fi),('brush',e)]]
        (p/'control_labels.txt').write_text('\n\n'.join(labels))
        build(p,p/'control_labels.txt',p/'letters.png',n)
    for shift,bias in [(0,0),(1,-10),(1,10)]:
        answer=infer(p,p/'letters.png',n,shift,bias)
        assert answer==json.loads((p/'gt.json').read_text())
    cuts,ink,dyes,mass=census(p,cols=n)
    a,b=read_atlas(p/'letters.png',[cuts,ink])[0]
    assert np.array_equal(np.argsort(b)[a],matches)
    assert np.array_equal(mass.round(),actual)
    print('Exact match counts',len(matches),len(mass))
    datums=dyes.argmax(0)
    r=mass.round().astype(int)
    def alt(label,perm,d=datums,weights=r):
        print(label,'right joins',(perm==matches).sum(),'exact masses',(weights[perm]==r[matches]).sum(),'best',solve(weights[perm].reshape(36,n),d)[0])
    alt('Row order',np.arange(len(r)))
    alt('Empty sleeves',matches,weights=np.zeros_like(r))
    alt('Global zero',matches,[0,0])
    alt('Slave right',matches,[datums[0],datums[0]])
    ga,gb=map(glyphs,[cuts,ink])
    def hog(plane):
        gy,gx=np.gradient(plane.astype(float))
        angle=np.arctan2(gy,gx)*9/np.pi%9
        delta=np.abs(np.arange(9)-angle[:,:,None])
        bins=(np.hypot(gx,gy)[:,:,None]*np.maximum(0,1-np.minimum(delta,9-delta)))
        cells=bins.reshape(4,7,4,7,9).sum((1,3))
        blocks=np.array([cells[i:i+2,j:j+2].ravel() for i in range(3) for j in range(3)])
        return blocks/(np.linalg.norm(blocks,axis=1)[:,None]+1e-6)
    def run(a,b,name):
        row,col=linear_sum_assignment(cdist(np.reshape(a,(len(r),-1)),np.reshape(b,(len(r),-1)),'cosine'))
        alt(name,col)
    run(ga,gb,'Intensity')
    run([hog(x) for x in ga],[hog(x) for x in gb],'HOG')
    for j,side in enumerate([ga,gb]):
        near=cdist(side.reshape(len(r),-1),side.reshape(len(r),-1))/28
        np.fill_diagonal(near,np.inf)
        i,k=np.unravel_index(near.argmin(),near.shape)
        print('Nearest',j,divmod(i,n if not j else 16),divmod(k,n if not j else 16),near[i,k])
        loc=[fi[i]['old'],fi[k]['old']] if not j else [e[i]['brush'],e[k]['brush']]
        print(loc)
        wrong=matches.copy()
        if j:
            i,k=np.argsort(matches)[[i,k]]
        wrong[i],wrong[k]=wrong[k],wrong[i]
        alt('Near swap',wrong)
if __name__=='__main__':exp(Path(sys.argv[1]))
