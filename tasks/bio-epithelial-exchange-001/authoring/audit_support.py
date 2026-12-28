"""Explain which cells rule out the locally exact alternative distances."""
from pathlib import Path
import sys
import json
import numpy as np
from catalog import exact_cover
from extract import process
from stability import task


def audit(source,folder):
    meta=json.loads((task/'authoring/records.json').read_bytes())
    data=json.loads((task/'environment/assets/probes.json').read_bytes())
    probes=json.loads((task/'tests/gt.json').read_bytes())
    maps=[process(source/f'E{t}.tif')[1] for t in range(32)]
    # Locate each anonymous mark in its own frame, without using the ID key.
    indices=[{point:i for i,point in m.items()} for m in maps]
    raw=[indices[t][x,y] for t,x,y in data['points']]
    assert len(set(raw))==len(raw)
    pos=np.asarray([[m[i] for i in raw] for m in maps])
    pairs=data['pairs']
    forced,pool=exact_cover(pos,pairs)
    name={}
    for j,record in enumerate(pairs):
        a,b,s=forced[j]
        left,right=record['ids']
        name[a],name[b]=left,right
        assert meta[left][3]==a and meta[right][3]==b
        assert s==meta[left][1]==meta[right][1]
    detail=[]
    used=set(n for row in probes.values() for n in row['starts'])
    def describe(item):
        a,b,s=item
        return dict(left=name[a],right=name[b],start=s)
    for j,record in enumerate(pairs):
        item=dict(ids=record['ids'],squared_distances=record['squared_distances'],
                  chosen=describe(forced[j]),queries=[k for k,row in probes.items()
                           if set(record['ids'])&row['starts'].keys()],
                  other_exact_matches=[describe(u) for u in pool[j] if u!=forced[j]])
        detail.append(item)
    result=dict(matches=sum(map(len,pool)),ambiguous=sum(len(r)>1 for r in pool),
                required_records=sum(bool(set(r['ids'])&used) for r in pairs),
                ambiguous_used=sum(bool(r['queries'] and r['other_exact_matches']) for r in detail),
                records=detail)
    folder.mkdir(exist_ok=True,parents=True)
    (folder/'alternatives.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print({k:v for k,v in result.items() if k!='records'})


if __name__=='__main__':
    audit(Path(sys.argv[1]),Path(sys.argv[2]))
