from pathlib import Path
import json,msgpack,numpy as np,os,sys
from PIL import Image
from scipy.spatial import cKDTree
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "solution"))
from field_index import detect,make_index
base=Path(__file__).resolve().parent.parent; src=Path(os.environ.get('VLE_DIFFRACTION_SOURCE',str(base.parent/'source')));assets=base/'environment/assets'
D=msgpack.unpackb((src/'refined.refl').read_bytes(),raw=False,strict_map_key=False)[2]['data']
a=lambda k,dt,d:np.frombuffer(D[k][1][1],dt).reshape(-1,d)
ids=a('id','<i4',1).ravel();hkl=a('miller_index','<i4',3);xyz=a('xyzobs.px.value','<f8',3);bb=a('bbox','<i4',6);cal=a('xyzcal.px','<f8',3)
frames=[np.load(src/f'sum_{i:02}.npy',mmap_mode='r') for i in range(1,26)]
index=make_index(json.loads((assets/'calibration.json').read_text()))
trees=[];seq=[]
for frame in range(25):
 rows=np.where((ids>=0)&(bb[:,4]<=frame)&(bb[:,5]>frame))[0]
 seq.append(rows);trees.append(cKDTree(xyz[rows,:2]))
rng=np.random.default_rng(934193)
fields=[];truth={};evidence={}
# Candidate locations are sampled independently over the real detector, then
# accepted only if each significant observed peak has a matching source entry.
for n in range(22000):
 start=int(rng.integers(1,21));ox=int(rng.integers(120,2300));oy=int(rng.integers(120,2300));W=72
 if any(abs(ox-f['origin_xy'][0])<W and abs(oy-f['origin_xy'][1])<W and abs(start-f['frames'][0]['scan_frame'])<5 for f in fields):continue
 sub=[frames[i][oy:oy+W,ox:ox+W].astype(int) for i in range(start,start+4)]
 if any(t.shape!=(W,W) or t.max()>65534 or t.min()<0 for t in sub):continue
 obs=[];checks=[];midwrong=0;good=True
 for frame,t in zip(range(start,start+4),sub):
  seen=set()
  for x,y,snr,pk,xx,yy in detect(t):
   cand,gap,error,mid=index(ox+x,oy+y,frame)
   # Ensure stable margin in threshold decisions and in lattice assignments.
   if abs(snr-30)<1.0 or abs(pk-12)<.35 or gap<.025 or error>.10:good=False;break
   rows=seq[frame][trees[frame].query_ball_point([ox+x,oy+y],3.)]
   match=[i for i in rows if list(cand)==[int(ids[i]),*map(int,hkl[i])]]
   if len(match)!=1 or cand[0]<0 or tuple(cand) in seen:good=False;break
   i=match[0];seen.add(tuple(cand));obs.append([frame,*cand])
   if mid!=cand:midwrong+=1
   checks.append({'source_row':int(i),'label':[frame,*cand],'centroid_xy':[ox+x,oy+y],'gap':gap,'error':error,'snr':snr,'midpoint_label':[frame,*mid]})
  if not good:break
 # Require multiple spots across actual frames, some repeated reflections
 # from rotation continuity; challenge selecting all resolved peaks.
 if not good or len(obs)<8 or len(set(t[1] for t in obs))<3 or len(obs)-len(set(tuple(t[1:]) for t in obs))<1:continue
 if midwrong==0 and rng.random()>.65:continue
 field_id=f'field_{len(fields):02}'
 fs=[]
 for frame,t in zip(range(start,start+4),sub):
  name=f'{field_id}_frame{frame:02}.png'
  Image.fromarray(t.astype(np.uint16)).save(assets/name)
  fs.append({'file':name,'scan_frame':frame})
 f={'id':field_id,'origin_xy':[ox,oy],'frames':fs}
 fields.append(f);truth[field_id]=sorted(obs);evidence[field_id]=checks
 print(field_id,len(obs),'midwrong',midwrong,flush=True)
 if len(fields)==24:break
print('total',len(fields),sum(map(len,truth.values())))
(assets/'fields.json').write_text(json.dumps(fields))
(base/'tests/gt.json').write_text(json.dumps({'fields':truth}))
(base/'authoring/source_matches.json').write_text(json.dumps(evidence))
