"""No-pixel control and privileged Delaunay control with known tracks."""
import json
from pathlib import Path
from collections import defaultdict, Counter
from itertools import combinations
import sys
import numpy as np
from scipy.spatial import Delaunay
from extract import process

TASK=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(TASK/'tests'))
from evaluate import evaluate


def mesh(ids,points):
    edges=defaultdict(set)
    for triangle in Delaunay(points).simplices:
        cells=[ids[i] for i in triangle]
        for c,d in combinations(cells,2):
            c,d=sorted((c,d))
            edges[c,d].update(set(cells)-{c,d})
    links=defaultdict(list)
    for (c,d),opposite in edges.items():
        if len(opposite)==2:
            a,b=opposite
            links[a].append((c,d,b))
            links[b].append((c,d,a))
    return {k:sorted(v) for k,v in links.items()}


def run(source,out):
    out.mkdir(parents=True,exist_ok=True)
    read=lambda rel:json.loads((TASK/rel).read_text(encoding="utf8"))
    inputs=read('environment/assets/probes.json')
    cells=sorted(n for r in inputs['pairs'] for n in r['ids'])
    names=list(cells)
    points=np.array(inputs['points'])[:,1:]
    fixed=mesh(names,points)
    predictions={}
    for k,p in inputs['queries'].items():
        a=names[np.argmin(np.linalg.norm(points-p['A_last'],axis=1))]
        predictions[k]=dict(A=a,rings=[fixed.get(a,[])]*3)
    save=lambda k,obj:(out/(k+'.json')).write_text(json.dumps(obj,indent=2)+'\n',encoding='utf8')
    def attach_start(rows, dates):
        for row in rows.values():
            ids={row['A']}|{n for r in row['rings'] for z in r for n in z}
            row['starts']={i:dates.get(i,0) for i in sorted(ids)}
        return rows
    save('no_images',attach_start(predictions,{}))
    gt=read('tests/gt.json')
    records=[process(source/f'E{t}.tif') for t in range(32)]
    reverse=[{tuple(v):i for i,v in obs[1].items()} for obs in records]
    manifest=read('authoring/records.json')
    known={n:w[1] for n,w in manifest.items()}
    named={manifest[n][0]:n for n in cells}
    # Privileged control sees every persistent center and identity in each frame.
    ids=sorted(set.intersection(*(set(r[0]) for r in records)))
    labels=[named.get(i,'anonymous'+str(i)) for i in ids]
    per_frame=[mesh(labels,np.array([f[0][i] for i in ids])) for f in records]
    perfect={}
    for k,p in inputs['queries'].items():
        a=gt[k]['A']
        windows=[]
        for l,h in p['windows']:
            freq=Counter(r for j in range(l,h+1) for r in per_frame[j].get(a,[]) if all(n in known for n in r))
            windows.append(sorted(r for r,w in freq.items() if w*2>h-l+1))
        perfect[k]=dict(A=a,rings=windows)
    save('true_centers',attach_start(perfect,known))
    save('endpoint_hold',attach_start({k:dict(A=v['A'],rings=[v['rings'][j] for j in (0,0,2)]) for k,v in gt.items()},known))
    report={}
    for name in ('no_images','true_centers','endpoint_hold'):
        pred_path=out/(name+'.json')
        score=evaluate(TASK/'tests/gt.json',pred_path)
        rows=json.loads(pred_path.read_bytes())
        score['correct_centers']=sum(v['A']==gt[k]['A'] for k,v in rows.items())
        score['correct_rings']=sum(ref==pred for k,v in rows.items() for ref,pred in zip(gt[k]['rings'],v['rings']))
        report[name]=score
        print(name,{k:v for k,v in score.items() if k!='mismatches'})
    save('report',report)


if __name__=='__main__':
    run(Path(sys.argv[1]),Path(sys.argv[2]))
