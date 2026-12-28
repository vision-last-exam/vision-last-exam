"""Build a frozen task using only the original frames and corrected tracks."""
import argparse
from pathlib import Path
import json, random
import numpy as np
from PIL import Image
from extract import process
from topology import ring
from catalog import make_index
from geometry import Geometry

HERE=Path(__file__).resolve().parent
def write(path,data):
    path.parent.mkdir(exist_ok=True,parents=True)
    path.write_bytes((json.dumps(data,indent=2,sort_keys=True)+"\n").encode())


def copy_frame(source, target):
    data = source.read_bytes()
    pos = 8
    out = bytearray(data[:pos])
    while pos < len(data):
        end = pos + 12 + int.from_bytes(data[pos:pos+4], "big")
        if data[pos+4:pos+8] in (b'IHDR', b'IDAT', b'IEND'):
            out.extend(data[pos:end])
        pos = end
    target.write_bytes(out)
    with Image.open(source) as x, Image.open(target) as y:
        assert x.mode == y.mode == 'L' and x.size == (877, 765)
        assert np.array_equal(np.asarray(x), np.asarray(y))


def build(source,output):
    sites=json.loads((HERE/'panel.json').read_text(encoding='utf8'))
    assets=output/'environment/assets'
    images=assets/'frames'
    images.mkdir(parents=True,exist_ok=True)
    for t in range(32):
        copy_frame(source/f'E{t}.png',images/f'{t:02d}.png')
    maps=[process(source/f'E{t}.tif') for t in range(32)]
    core=set.intersection(*(set(x[0]) for x in maps))
    groups=[]
    for z in sites:
        focus=z['raw']
        required={focus}
        for lo,hi in z['windows']:
            xy,seed,areas,graph,links,border,_=maps[lo]
            status,rows,weak=ring(focus,links,graph,core-border)
            assert status=='accepted'
            required.update(v for u in rows for v in u)
        groups.append(required)
    label,pairs,dates,points=make_index(maps,core,groups)
    queries, answers, notes = {}, {}, {}
    data={}
    for t,(xy,seeds,areas,graph,links,border,_) in enumerate(maps):
        relevant=[z['raw'] for z in sites if any(l<=t<=h for l,h in z['windows'])]
        if not relevant:continue
        geom=Geometry(source/f'E{t}.tif')
        for a in relevant:
            verdict,triples,weak=ring(a,links,graph,core-border)
            assert verdict=='accepted'
            status,n=geom.audit(a,triples)
            assert status=='accepted'
            data[a,t]=(sorted([*sorted((label[c],label[d])),label[b]] for c,d,b in triples),weak,n)
    seen=set()
    for i,z in enumerate(sites,1):
        key=f'Q{i:02d}'
        a=z['raw']
        queries[key]=dict(A_last=maps[-1][1][a],windows=z['windows'])
        rings, checks=[], []
        for l,h in z['windows']:
            items=[data[a,t] for t in range(l,h+1)]
            assert all(item[0]==items[0][0] for item in items)
            assert sum(item[2]>=3 for item in items)>=2
            rings.append(items[0][0])
            checks.append(dict(size=len(items[0][0]),minimum_separators=[w[1] for w in items],
                               minimum_chain=[w[2] for w in items]))
        ids={label[a]}|{cell for obs in rings for triple in obs for cell in triple}
        assert seen.isdisjoint(ids)
        seen.update(ids)
        answers[key]=dict(A=label[a],rings=rings,starts={n:dates[n] for n in ids})
        notes[key]=dict(raw_id=a, windows=checks)
    write(assets/'probes.json',dict(pairs=pairs,points=points,queries=queries))
    write(output/'tests/gt.json',answers)
    write(output/'authoring/evidence.json',notes)
    print(len(queries),'queries,',len(seen),'distinct cells')


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('source',type=Path)
    cli.add_argument('output',type=Path)
    args=cli.parse_args()
    build(args.source,args.output)
