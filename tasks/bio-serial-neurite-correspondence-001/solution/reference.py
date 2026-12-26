
import argparse,json
from pathlib import Path
import numpy as np
from PIL import Image
from propagate import flows,predict_votes,major
def main():
    p=argparse.ArgumentParser();p.add_argument('--workspace',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    m=json.loads((a.workspace/'manifest.json').read_text());out={'queries':{},'relations':{}}
    for group in m['groups']:
        raw=np.stack([np.asarray(Image.open(a.workspace/v).convert('L')) for v in group['sections']])
        anchors=[(0,np.asarray(Image.open(a.workspace/group['start_anchor']))),(len(raw)-1,np.asarray(Image.open(a.workspace/group['end_anchor'])))]
        fs=flows(raw)
        for z in sorted(set(q['section'] for q in group['queries'])):
            rows=[q for q in group['queries'] if q['section']==z];xy=np.array([q['xy'] for q in rows])
            votes=predict_votes(fs,anchors,z,xy);p0,conf=major(votes)
            for i,q in enumerate(rows):
                if min(conf[:,i])<3:raise RuntimeError('No image-based correspondence consensus for '+q['id'])
                out['queries'][q['id']]={'start_id':int(p0[0,i]),'end_id':int(p0[1,i])}
        print(group['id'],len(group['queries']),'landmarks',flush=True)
    for p in m['query_pairs']:
        q,r=[out['queries'][i] for i in p['query_ids']]
        out['relations'][p['id']]=q==r
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()
