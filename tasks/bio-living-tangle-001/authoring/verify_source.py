"""Reconstruct the partition independently by projection onto the published polylines."""
import argparse
import csv
import hashlib
from itertools import combinations
import json
import math
import zipfile
from pathlib import Path

def distance(p,line):
    vertices=list(zip(line["x"],line["y"]))
    best=math.inf
    for (x,y),(xx,yy) in zip(vertices,vertices[1:]):
        u,v=xx-x,yy-y
        t=max(0,min(1,((p[0]-x)*u+(p[1]-y)*v)/max(1e-16,u*u+v*v)))
        best=min(best,math.hypot(x+t*u-p[0],y+t*v-p[1]))
    return best

def read(path):
    return json.loads(path.read_text(encoding='utf-8'))

def verify(source,task):
    sections=read(task/'authoring/sections.json')
    assets=task/'environment/assets'
    inputs=read(assets/'points.json')
    assert set(sections)==set(inputs) and len(sections)==len(set(sections.values()))
    answer={}
    witnesses={}
    own,wider,spans=[],[],[]
    frames=set()
    origins={}
    with zipfile.ZipFile(source) as z:
        raw=json.loads(z.read('labeled_data/labels.json'))
        for clip,k in sections.items():
            obs=inputs[clip]
            video,frame,_=k.rsplit('_',2)
            origins[clip]=(video,int(frame),raw[k]['origins'])
            for j in range(11):
                data=(assets/clip/f'{j:02d}.png').read_bytes()
                assert data==z.read(f'labeled_data/frames/{k}/{j:02d}.png')
                frames.add(hashlib.sha256(data).digest())
            lines=raw[k]['splines']
            groups={}
            witnesses[clip]={}
            for key,point in obs.items():
                assert len(point)==2 and all(type(e)==int and 0<=e<256 for e in point)
                (d,i),(other,_) = sorted((distance(point,s),i) for i,s in enumerate(lines))[:2]
                assert d<=.55 and other>=3.49, (clip,key,d,other)
                own.append(d)
                wider.append(other)
                groups.setdefault(i,[]).append(key)
                witnesses[clip][key]=dict(index=i,own=round(d,5),other=round(other,5))
            assert max(map(len,groups.values()))<=2
            pairs=sorted(sorted(v) for v in groups.values() if len(v)==2)
            singles=sorted(v[0] for v in groups.values() if len(v)==1)
            for a,b in pairs:
                spans.append(math.dist(obs[a],obs[b]))
            answer[clip]=dict(pairs=pairs,singles=singles)
    assert max(spans)<=36
    assert len(frames)==11*len(inputs)
    gaps=[max(abs(x-y) for x,y in zip(p,q))
          for (v,f,p),(w,g,q) in combinations(origins.values(),2)
          if v==w and abs(f-g)<=10]
    assert min(gaps)>=256
    with (task/'authoring/marks.csv').open(encoding='utf-8',newline='') as f:
        rows=list(csv.DictReader(f))
    assert len(rows)==len(own)==len({(r['clip'],r['mark']) for r in rows})
    for row in rows:
        clip,key=row['clip'],row['mark']
        assert row['section']==sections[clip]
        assert int(row['spline_index'])==witnesses[clip][key]['index']
    # Load the withheld target only once all memberships have been derived.
    assert answer==read(task/'tests/gt.json')
    summary=dict(images=len(frames),points=len(own),pairs=len(spans),
                 concurrent_crop_pairs=len(gaps),min_origin_linf_px=min(gaps),
                 max_own_px=max(own),min_other_px=min(wider),max_pair_chord_px=max(spans))
    return dict(summary=summary,projections=witnesses)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('archive',type=Path)
    p.add_argument('--output',type=Path)
    args=p.parse_args()
    if not __debug__:
        raise SystemExit("Run Python without -O so the checks execute")
    data=verify(args.archive,Path(__file__).resolve().parents[1])
    if args.output:
        args.output.write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(data['summary'],indent=2))
