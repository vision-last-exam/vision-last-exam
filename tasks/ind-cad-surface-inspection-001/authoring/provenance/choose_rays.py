from pathlib import Path
import json,numpy as np,sys
from PIL import Image
from scipy.ndimage import distance_transform_edt
from geometry import ply
from raycast import Mesh,query
root=Path.cwd();base=root.parent;old=base/'pose/task';v5=base/'pose-v5/task';assets=v5/'environment/assets'
gt=json.load(open(v5/'tests/gt.json'));cal=json.load(open(assets/'calibration.json'));K={k:np.array(c['camera_K']) for k,c in cal.items()}
mask={k:np.array(Image.open(assets/k/'mask.png'))>0 for k in K}
dep={k:np.array(Image.open(old/'environment/assets'/k/'depth.png'))*cal[k]['depth_scale_mm'] for k in K}
dist={k:distance_transform_edt(mask[k]) for k in K};pairs=[('P01','P02'),('P02','P01'),('P04','P05'),('P05','P04')]
def sensor_ok(k,uv,z,tol=6):
 x,y=np.rint(uv).astype(int)
 return 0<=y<mask[k].shape[0] and 0<=x<mask[k].shape[1] and dist[k][y,x]>=4 and dep[k][y,x]>0 and abs(dep[k][y,x]-z)<=tol
def select(cand,n):
 if len(cand)<n:raise RuntimeError(('not enough stable candidates',len(cand),n))
 # greedily spatially dispersed, starting lexicographically first
 chosen=[cand[0]];remaining=cand[1:]
 while len(chosen)<n:
  p=max(remaining,key=lambda q:min(np.linalg.norm(np.array(q[0])-np.array(r[0])) for r in chosen));chosen.append(p);remaining.remove(p)
 return chosen
out=[];answers={};provenance=[]
for u,v in pairs:
 V,F=ply(assets/u/'model.ply');mesh=Mesh(V,F);groups={'visible':[],'occluded':[]}
 H,W=mask[u].shape
 for y in range(6,H-6,5):
  for x in range(6,W-6,5):
   if dist[u][y,x]<6 or dep[u][y,x]==0:continue
   q=query(mesh,gt,K,u,v,(x,y))
   if q is None:continue
   a,gap,zfront=q;vis=a['visibility']
   if abs(dep[u][y,x]-a['depth_mm'])>6:continue
   if vis=='visible' and abs(gap)>.5:continue
   if vis=='occluded' and gap<15:continue
   if not sensor_ok(v,a['target_uv'],zfront,8):continue
   # perturb image sampling coordinates independently to exclude near occlusion boundaries
   good=True
   for dx,dy in [(2,0),(-2,0),(0,2),(0,-2)]:
    p=query(mesh,gt,K,u,v,(x+dx,y+dy))
    if p is None or p[0]['visibility']!=vis or abs(p[0]['depth_mm']-a['depth_mm'])>3 or (vis=='occluded' and p[1]<12) or (vis=='visible' and abs(p[1])>.5):
     good=False;break
   if good:groups[vis].append(((x,y),a,gap,zfront))
 print(u,v,{k:len(z) for k,z in groups.items()},flush=True)
 # At least four occluded and six visible examples per direction, if distinct geometry provides them.
 nocc=max(12-len(groups['visible']),min(6,len(groups['occluded'])));nvis=12-nocc
 if nocc<2 or nvis<2:raise RuntimeError('insufficient occlusion support')
 sel=select(groups['visible'],nvis)+select(groups['occluded'],nocc)
 # neutral spatial ordering; does not reveal labels
 sel.sort(key=lambda r:(r[0][1],r[0][0]))
 for uv,a,gap,zfront in sel:
  k=f'Q{len(out)+1:02d}';out.append({'id':k,'source':u,'target':v,'source_uv':list(uv)});answers[k]=a
  provenance.append({'id':k,'source_sensor_depth_mm':float(dep[u][uv[1],uv[0]]),'target_cad_front_depth_mm':zfront,'target_cad_visibility_gap_mm':gap})
(root/'queries.json').write_text(json.dumps(out,indent=2)+'\n');(root/'ray_gt.json').write_text(json.dumps(answers,indent=2)+'\n');(root/'ray_provenance.json').write_text(json.dumps(provenance,indent=2)+'\n')
