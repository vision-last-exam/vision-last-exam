"""Audit the blind reconstruction against a previously written physical record."""
from pathlib import Path
import sys
import numpy as np
from PIL import Image
from scipy.optimize import linear_sum_assignment
from scipy.spatial import cKDTree
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'solution'))
from recover import *


def chord(pair):
    # Fit the zero-bow clamped path in each eye and take the best one-to-one
    # assignment by proportion of the path overlapping a bright sleeve.
    l,r=np.where(abs(np.subtract.outer(np.arange(Q),np.arange(Q)))<=19)
    y=np.arange(25,376,3)
    t=(y+.5)/400
    x=(96+32*l[:,None]+(32*(r-l))[:,None]*(3-2*t)*t*t).astype(int)
    cost=np.full((Q,Q),10.)
    cost[l,r]=-sum((im[y,x,0]>80).mean(1) for im in pair)
    return linear_sum_assignment(cost)[1]


def connected(sets):
    out=[]
    for table in sets:
        src=np.repeat(np.arange(36),3)
        for order in table:
            src=src[np.argsort(order)]
        out.append(src.reshape(-1,3))
    return np.array(out)


def compare(assets,physical,curves):
    rec=dict(np.load(physical))
    paths=np.load(curves,mmap_mode='r')
    networks,h=layout(assets)
    count=exposure(assets,True)
    w=witnesses(assets,h)
    assert np.array_equal(h,rec['hand'])
    network=connected(rec["runs"])
    assert any(np.array_equal(network,m) for m in networks)
    assert count==rec["down"][0,:,1].sum()
    for r,i,m,d in w:
        assert m==rec['down'][r,i,1]
        assert d==int(rec['active'][r,i])*np.sign(rec['angular'][r,i])
    print('Recovered all pivots and terminal observations')
    bare=[]
    mono=np.zeros(2,int)
    wrong=None
    clearance=1e9
    min_red=255
    true_singles=0
    for i in range(7):
        images=[np.asarray(Image.open(assets/f'{side}{i+1}.jpg')) for side in ('reed','leaf')]
        naive=[]
        for j in range(6):
            start=144+400*j
            pair=[im[start:start+400] for im in images]
            matches,views,d=stereo(pair)
            ref=rec["runs"][i,j]
            assert matches[np.arange(108),ref].all()
            true_singles+=int((matches.sum(1)==1).sum())
            naive.append(chord(pair))
            # Cross-eye ambiguity witness from the conservative first pass.
            for k,a in enumerate(views):
                mono[k]+=a.sum()-108
                u,v=np.where(np.triu(a[:,ref]&a[:,ref].T,1))
                if len(u) and wrong is None:
                    wrong=(i+1,j+1,k,u[0]+1,v[0]+1,ref[u[0]]+1,ref[v[0]]+1)
            # Direct camera compliance for all covered scanlines. Use the
            # actual piecewise-linear centerlines passed to the renderer.
            curve=paths[i,j]
            t=np.arange(23,377)+.5
            b=(t//4).astype(int)*4
            part=curve[:,b]+(curve[:,b+4]-curve[:,b])*((t-b)/4)[None,:,None]
            for k,im in enumerate(pair):
                x=part[:,:,0]+(-1)**(i+k)*.42*part[:,:,1]
                red=cv2.erode(im[:,:,0],cv2.getStructuringElement(cv2.MORPH_CROSS,(3,3)))
                min_red=min(min_red,int(red[t.astype(int),x.astype(int)].min()))
            # Independent sampled 3D clearance across all distinct sleeves.
            coords=np.concatenate([curve,np.broadcast_to(np.arange(401)[None,:,None],(108,401,1))],axis=2)
            tree=cKDTree(coords.reshape(-1,3))
            pairs=tree.query_pairs(7,output_type='ndarray')
            diff=pairs[pairs[:,0]//401!=pairs[:,1]//401]
            if len(diff):
                clearance=min(clearance,np.linalg.norm(tree.data[diff[:,1]]-tree.data[diff[:,0]],axis=1).min())
        bare.append(naive)
    assert clearance>=7 and min_red>=80
    print('3D sampled separation >=7 mm. Minimum visible core red',min_red)
    print('Forced segments',true_singles,'Excess mono edges',mono,'Single-eye swap',wrong)
    print('Zero-bow Hungarian links',np.sum(bare==rec['runs']),'of',rec['runs'].size)
    errs=None
    for hypothesis in networks:
        cand,e,totals=invert(hypothesis,h,w)
        first_bad=totals!=count
        # Union over all retained endpoint assignments. These are supersets
        # of what the complete camera data can admit.
        measures=np.column_stack([first_bad,e[:,0].sum(0),e[:,1].sum(0),
                     e[:,2].sum(0),e[:,:2].sum((0,1)),
                     e[:,:2].sum((0,1))+first_bad,
                     e[:,0].sum(0)+first_bad,e[:,1].sum(0)+first_bad,
                     e[:,2].sum(0)+first_bad,e[:,[0,2]].sum((0,1))+first_bad,
                     *[e[7*g:7*g+7,:2].sum((0,1))+first_bad for g in range(3)]])
        errs=measures if errs is None else np.minimum(errs,measures)
    ids=rec['inlet']
    dist=errs[:,5]
    print('Optical branches',len(networks),'total sets',len(dist))
    assert np.array_equal((cand==ids).all(1),dist==0)
    labels=['exposure only','center only','turn only','fracture only','film only','all evidence',
            'center + exposure','turn + exposure','fracture + exposure','center + fracture + exposure',
            'tier 5 + exposure','tier 6 + exposure','tier 7 + exposure']
    for label,e in zip(labels,errs.T):
        print(label,int(sum(e==0)))
    print('Nearest competing score',min(dist[dist>0]),'ties',sum(dist==min(dist[dist>0])))
    # For the prerepair camera audit compare full drops from tier two onwards.
    for guess in cand[errs[:,4]==0]:
        x=np.isin(np.arange(N),guess).astype(int)
        full=[]
        for r,p in enumerate(network):
            l,m,rr=p.T
            full.append(x[p])
            x=np.abs(np.sign(x[rr]-x[l]+(1-2*h[r])*x[m]))
        full=np.array(full)
        print('Film candidate',(guess+1).tolist(),'first middle',sum(full[0,:,1]),
              'different first arrival bits',np.sum(full[0]!=rec['down'][0]),
              'different later arrival bits',np.sum(full[1:]!=rec['down'][1:]))
    print('Canceled catches',np.sum(rec['down'].any(2)&~rec['active']),
          'released',np.sum(rec['active']),'of',rec['active'].size,
          'total drops',rec['down'].sum())
    _,base,naive_middle=invert(connected(bare),h,w)
    residual=base[:,:2].sum(axis=(0,1))+(naive_middle!=count)
    simple=cand[np.argmin(residual)]
    print('Zero-bow prediction',(simple+1).tolist(),'hits',len(set(ids)&set(simple)),
          'min residual',residual.min())
    print('Text and metadata default first five hits',int((ids<5).sum()))
    # A monotone model treating any arriving ball as sufficient.
    or_scores=(totals!=count).astype(int)
    active=np.zeros((len(cand),36),bool)
    active[np.arange(len(cand))[:,None],cand]=True
    for stage,a in enumerate(network):
        l,m,r=a.T
        nxt=active[:,l]|active[:,m]|active[:,r]
        for z,i,center,turn in w:
            if stage==z:
                or_scores+=(center!=active[:,m[i]])
                or_scores+=(bool(turn)!=nxt[:,i])
        active=nxt
    mono_guess=cand[np.argmin(or_scores)]
    print('Any impact fires',(mono_guess+1).tolist(),'hits',len(set(ids)&set(mono_guess)),
          'min residual',or_scores.min(),'ties',sum(or_scores==or_scores.min()))


if __name__=='__main__':
    compare(Path(sys.argv[1]),sys.argv[2],sys.argv[3])
