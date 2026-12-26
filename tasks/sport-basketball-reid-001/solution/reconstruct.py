import numpy as np,json,sys
from pathlib import Path
from scipy.optimize import linear_sum_assignment
from PIL import Image
def feat(crop):
 d=np.asarray(crop.resize((12,24)),dtype=float)/255
 z=d[:,3:-3]; feats=[]
 for v in [z[:8],z[8:16],z[16:]]:
  bins=np.floor(v*4).astype(int).clip(0,3); cls=bins[:,:,0]*16+bins[:,:,1]*4+bins[:,:,2]
  hist=np.bincount(cls.ravel(),minlength=64).astype(float);hist/=hist.sum();feats.extend(np.sqrt(hist))
 return feats
def read_frame(p,frame):
 items=frame['proposals']; ids=[q['label'] for q in items]
 xy=np.array([q['location_xy'] for q in items])
 desc=np.array([feat(Image.open(p/q['crop']).convert('RGB')) for q in items])
 return ids,xy,desc
def solve(p,aw=2500,appearance=True):
 gt={}; audit=[]
 for trial in json.loads((p/'proposals.json').read_text())['trials']:
  frames=trial['frames']; anchor,prev,d=read_frame(p,frames[0]); d0=d.copy(); prev2=prev.copy(); results={}
  for j,f in enumerate(frames[1:],1):
   ids,xy,desc=read_frame(p,f); pred=prev+.45*(prev-prev2)
   cost=((pred[:,None]-xy[None])**2).sum(-1)
   if appearance:cost+=aw*(((d[:,None,:]-desc[None])**2).sum(-1)*.8+((d0[:,None,:]-desc[None])**2).sum(-1)*.2)
   rr,cc=linear_sum_assignment(cost); best=cost[rr,cc].sum()
   alt=1e18
   for i,k in zip(rr,cc):
    c=cost.copy();c[i,k]=1e12;r,w=linear_sum_assignment(c);alt=min(alt,c[r,w].sum())
   audit.append(float(alt-best)); results[f'frame_{j}']={a:ids[c] for a,c in zip(anchor,cc)}
   prev2=prev;prev=xy[cc];d=.65*d+.35*desc[cc]
  gt[trial['id']]=results
 return {'clips':gt},audit
if __name__=='__main__':
 p=Path(sys.argv[1]);out,audit=solve(p);Path(sys.argv[2]).write_text(json.dumps(out,indent=2)+'\n');print('minimum unique assignment cost gap',min(audit))
