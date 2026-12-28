"""Recreate the per-link evidence and independently check uniqueness from input files."""
import argparse
from collections import Counter
import json
from pathlib import Path
import runpy
import numpy as np
from scipy.spatial.distance import cdist
from PIL import Image

HERE = Path(__file__).resolve().parent
trace = runpy.run_path(str(HERE.parent / 'solution/solve.py'))['trace']
examine = runpy.run_path(str(HERE / 'medial.py'))['examine']
alternatives = runpy.run_path(str(HERE / 'partitions.py'))['alternative_counts']

def observations(m,delta=0):
    # delta=+1 is the more generous interpretation and -1 the more demanding one.
    def both(t):
        return t[...,None]&t[...,None,:]
    D=cdist(m['xy'][5],m['xy'][5])
    agree=both(np.linalg.norm(m['xy']-m['traj'],axis=-1)<=2.25)
    rOK=both(m['back']<=2+.12*delta)
    sOK=both(m['fb']<=2+.12*delta)
    parts=both(m['hits']<=1.75+.10*delta)
    vis=(m['scores']>=.60-.05*delta).sum(1)>=3
    arc=(m['dist']>=5)&(m['dist']<=36)
    gap=(m['labels'][...,None]!=m['labels'][...,None,:])&parts
    unbroken=(parts&arc).sum(1)>=2
    track=(parts&(arc|m['cross'].astype(bool))).sum(1)>=2
    gap=(gap[:,:3].sum(1)>=2)&rOK&sOK&agree
    return D, rOK&vis, sOK&track, agree,gap,unbroken

def edges(a):
    return list(zip(*np.where(np.triu(a,1))))

def witness_frames(x,i,j):
    return [f'{n:02d}' for n in np.flatnonzero(x[:,i,j])]

def audit(src):
    pts=json.loads((src/'points.json').read_text(encoding='utf8'))
    partitions,details,ablations={},{},{}
    counts=Counter()
    for key,marks in pts.items():
        names=list(marks)
        n=len(names)
        xy=np.array(list(marks.values()),float)
        frames=np.stack([np.array(Image.open(src/key/f'{j:02d}.png')) for j in range(11)])
        path,back,scores=trace(frames,xy)
        m=dict(traj=path,back=back,scores=scores,**examine(frames,xy))
        assert np.array_equal(m['xy'][5],np.array(list(marks.values()))) and np.array_equal(m['traj'][5],m['xy'][5])
        d,x,y,agree,gap,clear=observations(m,-1)
        _,X,Y,_,G,_=observations(m,1)
        near=(d>0)&(d<=36)
        forced=near&(x.sum(0)>=2)&(y.sum(0)>=2)&(x&y&agree).any(0)&~G.any(0)
        possible=near&((X.sum(0)>=2)|(Y.sum(0)>=2))
        # Independent enumeration, with no mandatory links and no pair counts.
        variants = alternatives(names, near, X, Y, gap, G)
        assert np.array_equal(forced,possible),key
        assert np.array_equal(forced,forced.T) and forced.sum(0).max()<=1
        unmatched=~forced.any(0)
        lone=unmatched[:,None]&unmatched[None,:]&(d>0)
        assert np.all((~lone)|(~near)|(gap.sum(0)>=2)),key
        # A lower graph contained in every admissible partition and an upper
        # graph containing every admissible link are now identical.
        pairlist=edges(forced)
        partitions[key]=dict(pairs=[[names[i],names[j]] for i,j in pairlist],
                             singles=[names[i] for i in np.flatnonzero(unmatched)])
        counts.update(clips=1,points=n,pairs=len(pairlist),singles=int(unmatched.sum()),
                      hypotheses=n*(n-1)//2,within_reach=len(edges(near)),
                      other_near=len(edges(near&~forced)),single_comparisons=len(edges(lone)),
                      single_near=len(edges(lone&near)),unique_clips=1)
        links=[]
        for i,j in pairlist:
            joint=x&y&agree
            counts['no_clear_mid']+=int(not clear[5,i,j])
            counts['needs_time_one_method']+=int(not (x[5,i,j] and y[5,i,j]))
            counts['needs_time_both_methods']+=int(not x[5,i,j] and not y[5,i,j])
            links.append(dict(pair=[names[i],names[j]],reciprocal=witness_frames(x,i,j),
                              medial=witness_frames(y,i,j),joint=witness_frames(joint,i,j),
                              unbranched_joint=witness_frames(joint&clear,i,j)))
        singles=[]
        for i,j in edges(lone):
            singles.append(dict(points=[names[i],names[j]],span_px=round(float(d[i,j]),3),
                                separate=witness_frames(gap,i,j) if near[i,j] else 'beyond span'))
        for name, (total, option) in variants.items():
            if not name.endswith('_control'):
                assert total==1 and option==partitions[key], (key,name,total)
        details[key]=dict(links=links,single_checks=singles,
                          feasible_partitions=variants['two_frames_either_detector'][0],
                          enumeration={name: v[0] for name,v in variants.items()})
        # Simple text and location baselines never see a pair count.
        for kind in ('all_single','nearest','mid_ridge','mid_medial'):
            if kind=='all_single':candidate=np.zeros_like(forced)
            elif kind=='nearest':
                ix=np.argmin(np.where(d>0,d,np.inf),axis=1)
                one=np.arange(n)[None,:]==ix[:,None]
                candidate=one&one.T&near
            else:
                candidate=(x[5] if kind=='mid_ridge' else y[5])&near
            res=ablations.setdefault(kind,Counter())
            res.update(correct_clips=int(np.array_equal(candidate,forced)),
                       correct_edges=len(edges(forced&candidate)),
                       extra_edges=len(edges(candidate&~forced)))
    return dict(counts=dict(counts),baselines=ablations,details=details),partitions

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('assets',type=Path)
    ap.add_argument('output',type=Path,help="New output directory outside the task")
    args=ap.parse_args()
    if not __debug__:
        raise SystemExit("Run Python without -O so the checks execute")
    args.output.mkdir(parents=True,exist_ok=False)
    evidence,answers=audit(args.assets)
    for path,data in [('certificate.json',evidence),('answer.json',answers)]:
        (args.output/path).write_text(json.dumps(data,indent=2)+chr(10),encoding='utf8',newline='\n')
    print(json.dumps(evidence['counts'],indent=2))
