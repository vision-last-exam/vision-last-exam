"""Compare predicted positions with the deposited tracks after inference."""
import json
from pathlib import Path
from collections import Counter
import sys
import numpy as np
from scipy.spatial import cKDTree
from extract import process

task=Path(__file__).resolve().parents[1]
read=lambda file:json.loads(file.read_bytes())


def compare(source,out):
    meta=read(task/'environment/assets/probes.json')
    ref=read(task/'tests/gt.json')
    maps=[process(source/f'E{i}.tif') for i in range(32)]
    persistent=sorted(set.intersection(*(set(m[0]) for m in maps)))
    index=[{p:i for i,p in m[1].items()} for m in maps]
    dates=read(task/'authoring/records.json')
    raw={n:i for n,(i,s,t,j) in dates.items()}
    for n,(i,s,t,j) in dates.items():
        assert index[t][tuple(meta['points'][j][1:])]==i
        assert t==meta['points'][j][0]
    for r in meta['pairs']:
        u,v=r['ids']
        s=dates[u][1]
        assert s==dates[v][1]
        xy=np.array([np.asarray(m[1][raw[v]])-m[1][raw[u]] for m in maps[s:s+3]])
        assert np.array_equal(np.square(xy).sum(1),r['squared_distances'])
    assert len(set(raw.values()))==len(raw) and set(raw.values())<=set(persistent)
    keys=sorted(raw)
    locations={k:[] for k in range(32)}
    for key,entry in ref.items():
        probe=meta['queries'][key]
        assert index[-1][tuple(probe['A_last'])]==raw[entry['A']]
        for (lo,hi),ring in zip(probe['windows'],entry['rings']):
            names={entry['A']} | {n for link in ring for n in link}
            for t in range(lo,hi+1):
                locations[t].extend(sorted(names))
    report={}
    for method in ('reference','secondary'):
        paths=np.load(out/method/('paths.npy' if method=='reference' else 'tracks.npy'))
        answer=np.load(out/method/'assignment.npy')
        index_by_name={n:int(y) for row,z in zip(meta['pairs'],answer) for n,y in zip(row['ids'],z[:2])}
        paths=paths[:,[index_by_name[n] for n in keys]]
        distances=[]
        for frame,names in locations.items():
            if not names:continue
            lookup=cKDTree([maps[frame][0][i] for i in persistent])
            points=paths[frame,[keys.index(n) for n in names]]
            d,i=lookup.query(points,k=2)
            assert all(persistent[j]==raw[n] for n,j in zip(names,i[:,0]))
            distances.append(d)
        correct,other=np.concatenate(distances).T
        report[method]=dict(observations=len(correct),
                            maximum_error_px=float(correct.max()),
                            nearest_competitor_px=float(other.min()),
                            minimum_gap=float((other-correct).min()))
    audit=read(out/'secondary/diagnostics.json')
    counts=Counter(v[0] for row in audit.values() for window in row['rings']
                   for entry in window for v in entry['support'])
    report['support_in_frames']=dict(counts)
    print(json.dumps(report,indent=2))


if __name__=='__main__':
    compare(Path(sys.argv[1]),Path(sys.argv[2]))
