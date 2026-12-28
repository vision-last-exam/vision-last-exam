"""Isolate membrane estimation by supplying true marker tracks to a watershed."""
import json
from pathlib import Path
import sys
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from skimage.segmentation import watershed
from extract import process

task = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(task/'solution'))
from solve import contact_graph, consensus, fmt
sys.path.insert(0,str(task/'tests'))
from evaluate import evaluate


def partition(im,markers,blur):
    m=len(markers)+1
    labels=np.zeros(im.shape,np.int32)
    labels[markers[:,1],markers[:,0]]=np.arange(1,m)
    seg=watershed(gaussian_filter(im,blur),markers=labels)
    edges=[]
    for s in (seg,seg.T):
        a,b=s[:,1:],s[:,:-1]
        changed=a!=b
        edges.append((np.minimum(a,b)*m+np.maximum(a,b))[changed])
    pairs,counts=np.unique(np.concatenate(edges),return_counts=True)
    return contact_graph(np.column_stack([pairs//m,pairs%m,counts]))


def run(source,out):
    out.mkdir(exist_ok=True,parents=True)
    load=lambda p:json.loads((task/p).read_bytes())
    data=load('environment/assets/probes.json')
    correct=load('tests/gt.json')
    coords=[process(source/f'E{t}.tif')[1] for t in range(32)]
    indices=[{point:i for i,point in tab.items()} for tab in coords]
    catalog=load('authoring/records.json')
    raw=[catalog[n][0] for n in sorted(catalog)]
    if len(set(raw))!=len(raw):raise ValueError('Invalid public markers')
    other=sorted(set.intersection(*(set(item) for item in coords))-set(raw))
    markers=[np.asarray([v[m] for m in raw+other]) for v in coords]
    frames=[np.asarray(Image.open(task/'environment/assets/frames'/f'{t:02d}.png'),float)
            for t in range(32)]
    result={}
    for tag,blur in [('raw',0.),('mild',.8),('strong',1.3)]:
        tables=[partition(im,points,blur) for im,points in zip(frames,markers)]
        proposal={}
        for key,v in data['queries'].items():
            focal=correct[key]['A']
            rings=[]
            for lo,hi in v['windows']:
                answer=consensus(tables,int(focal[1:]),lo,hi)
                rings.append([[fmt(m) for m in link] for link in (answer or []) if max(link)<=len(raw)])
            ids={focal}|{n for r in rings for link in r for n in link}
            proposal[key]=dict(A=focal,rings=rings,starts={n:catalog[n][1] for n in sorted(ids)})
        file=out/(tag+'.json')
        file.write_text(json.dumps(proposal,indent=2)+'\n',encoding='utf8')
        score=evaluate(task/'tests/gt.json',file)
        score['correct_rings']=sum(r==s for k,q in proposal.items()
                                   for r,s in zip(q['rings'],correct[k]['rings']))
        result[tag]=score
        print(tag, score.get('correct_queries'),score['correct_rings'],flush=True)
    (out/'report.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')


if __name__=='__main__':
    run(Path(sys.argv[1]),Path(sys.argv[2]))
