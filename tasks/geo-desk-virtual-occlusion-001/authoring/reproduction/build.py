import scipy.optimize
from geom import *
from rgb_sfm import reconstruct,norm,proj
from bundle import refine
from visibility import marker,trace_depth
from itertools import combinations
from collections import Counter
import json,random
from PIL import ImageDraw,ImageFont
ids=[235,215,225,250,255,265,270];names=['reference']+[f'view-{i+1}' for i in range(6)]
frames={n:frame(i) for n,i in zip(names,ids)};a=frames['reference'];ims={n:b[0] for n,b in frames.items()}
cv2.setRNGSeed(502);T,tracks,diag=reconstruct(ims,K,D);print(diag,flush=True)
TG={n:relative(a,b) for n,b in frames.items()};out=[]
for k,q in tracks.items():
 p=np.array(k);x,y=np.rint(p).astype(int)
 if not(35<x<605 and 35<y<445):continue
 patch=a[1][y-4:y+5,x-4:x+5]
 if np.min(patch)<.5 or np.ptp(patch)>.03:continue
 z=float(np.median(patch));xyz=ray([p])[0]*z;visible=[];measured={}
 for n,b in frames.items():
  if n=='reference':visible.append(n);measured[n]=z;continue
  if n not in q['obs']:continue
  uv,zz=reproj([p],[z],a,b);u,v=np.rint(uv[0]).astype(int)
  if not(8<u<632 and 8<v<472) or np.linalg.norm(uv[0]-q['obs'][n])>12:continue
  d=b[1][v-3:v+4,u-3:u+4]
  if np.min(d)<.5 or np.ptp(d)>.065 or abs(np.median(d)-zz[0])>.06:continue
  visible.append(n);measured[n]=float(np.median(d))
 if len(visible)<3:continue
 out.append({'xy':list(k),'depth':z,'xyz_gt':xyz.tolist(),'xyz_rgb':q['xyz'].tolist(),'visible':visible,'measured':measured,'max_reproject':q['reproject_max_error']})
scale=float(np.median([q['depth']/q['xyz_rgb'][2] for q in out]))
for q in out:q['scaled_error']=float(np.linalg.norm(np.array(q['xyz_rgb'])*scale-q['xyz_gt']))
rng=random.Random(8153);rng.shuffle(out);pts0=[]
for q in sorted(out,key=lambda q:(-len(q['visible']),q['scaled_error'])):
 if q['scaled_error']>.035 or any(np.linalg.norm(np.asarray(q['xy'])-p['xy'])<28 for p in pts0):continue
 pts0.append(q)
 if len(pts0)==20:break
assert len(pts0)==20
rng.shuffle(pts0);pts={chr(65+i):q for i,q in enumerate(pts0)};print('anchors',[(l,p['xy'],p['depth']) for l,p in pts.items()],flush=True)
G={};spreads={}
for l,q in pts.items():
 r=np.array(q['xyz_gt'])/q['depth'];inf=[]
 for n,z in q['measured'].items():
  R,t=TG[n];inf.append((z-t[2])/(R[2]@r))
 G[l]=np.median(inf)*r;spreads[l]=inf
s=G['O'][2];G={l:x/s for l,x in G.items()};TT={n:(R,-R.T@t/s) for n,(R,t) in TG.items()};print('normalizing depth',s,flush=True)
asset=Path('package/environment/assets')
for n,b in frames.items():
 im=Image.fromarray(b[0]);im.save(asset/(n+'.png'))
 if n=='reference':
  d=ImageDraw.Draw(im)
  try:font=ImageFont.truetype('DejaVuSans-Bold.ttf',16)
  except OSError:font=ImageFont.load_default()
  for l,p in pts.items():
   x,y=np.rint(p['xy']).astype(int);d.ellipse((x-5,y-5,x+5,y+5),outline='#00ff00',width=2);d.rectangle((x+7,y-17,x+23,y+3),fill='black');d.text((x+8,y-17),l,font=font,fill='yellow')
  im.save(asset/'reference-marked.png')
cal={'K':K.tolist(),'distortion':D.tolist(),'views':names,'anchors':{l:q['xy'] for l,q in pts.items()}};(asset/'intrinsics.json').write_text(json.dumps(cal,indent=2))
cv2.setRNGSeed(502);P0,tr,info=refine(ims,K,D);keys=np.asarray(list(tr));PG={}
for l,p in cal['anchors'].items():
 k=tuple(keys[np.argmin(np.linalg.norm(keys-np.array(p),axis=1))]);assert np.linalg.norm(np.asarray(k)-p)<.4;PG[l]=tr[k]['xyz']
sp=float(PG['O'][2]);PG={l:p/sp for l,p in PG.items()};PT={n:(R,-R.T@t/sp) for n,(R,t) in P0.items()};print(info,flush=True)
def sample_pool(mixed):
 rng=random.Random(6271);queries=[];labels=list(G)
 for a,b in combinations(labels,2):
  for w in [-.50,-.25,.25,.50,.75,1.25,1.50]:
   for n in frames:queries.append({'view':n,'weights':{a:1-w,b:w}})
 for a,b,c in combinations(labels,3):
  for coeff in [[.25,.25,.5],[.5,1.,-.5],[1.,-.5,.5],[-.5,.5,1.],[1.,1.,-1.]]:
   for n in frames:queries.append({'view':n,'weights':dict(zip([a,b,c],coeff))})
 if mixed:
  for a,b in combinations(labels,2):
   for coeff in [[.4,.4],[.6,.6],[.3,.5],[.5,.3],[.6,.2],[.2,.6],[.4,.8],[.8,.4]]:
    for n in frames:
     if n!='reference':queries.append({'view':n,'weights':dict(zip([a,b],coeff))})
 rng.shuffle(queries);by=Counter();good=[]
 for q in queries:
  n=q['view'];P,uv=marker(q,G,TT,K,D);u,v=np.rint(uv).astype(int)
  if not(25<u<615 and 25<v<455) or not .4<P[2]<1.8:continue
  d=frames[n][1][v-7:v+8,u-7:u+8]/s
  if np.min(d)<=0 or np.ptp(d)>.070:continue
  z=float(np.median(d));cl=z-P[2]
  if not .105<=abs(cl)<=.46:continue
  lab='front' if cl>0 else 'occluded';key=(n,lab)
  if by[key]>=(35 if mixed else 45):continue
  PP,puv=marker(q,PG,PT,K,D)
  if np.linalg.norm(puv-uv)>9:continue
  if any(x['view']==n and np.linalg.norm(np.asarray(x['uv_gt'])-uv)<5 for x in good):continue
  patch=cv2.cvtColor(frames[n][0],cv2.COLOR_RGB2GRAY)[v-5:v+6,u-5:u+6].astype(float)
  if np.std(patch)<9:continue
  good.append(dict(q,uv_gt=uv.tolist(),surface_gt=z,marker_gt=float(P[2]),clearance_gt=float(cl),status=lab,sensor_patch_spread=float(np.ptp(d))))
  by[key]+=1
  if len(good)>=(300 if mixed else 320):break
 print('physical candidates',len(good),'mixed',mixed,flush=True);valid=[]
 for q in good:
  p=trace_depth(q,K,D,ims,PG,PT)
  if p is None or p['score']<.58 or p['supporters']<2 or p['peak_gap']<.018:continue
  if abs(p['surface']-q['surface_gt'])>.055 or abs(p['clearance']-q['clearance_gt'])>.065:continue
  if (p['clearance']>0)!=(q['status']=='front'):continue
  valid.append(dict(q,rgb=p))
 print('validated',len(valid),Counter((c['view'],c['status']) for c in valid),flush=True);return valid
aff0=sample_pool(False);scaled0=sample_pool(True)
tol={'pixel':12.,'surface_depth':.065,'clearance':.080,'surface_point':.080}
def hit(uv,z,R,C):
 r=np.r_[norm([uv],K,D)[0],1.];return C+R.T@(r*z)
def add_evidence(q):
 n=q['view'];R,C=TT[n];r,c=PT[n];H=hit(q['uv_gt'],q['surface_gt'],R,C);Hp=hit(q['rgb']['uv'],q['rgb']['surface'],r,c)
 q['surface_point_gt']=H.tolist();q['surface_point_rgb']=Hp.tolist();q['rgb_hit_error']=float(np.linalg.norm(H-Hp))
 pp=[R@(G[l]-C) for l in G if n in pts[l]['visible']];xy=proj(pp,K,D);idx=np.argmin(np.linalg.norm(xy-np.array(q['uv_gt']),axis=1))
 q['oracle_sparse_nearest_depth']=float(pp[idx][2]);q['oracle_sparse_nearest_error']=abs(q['surface_gt']-pp[idx][2]);return q['rgb_hit_error']<=.070
aff=[q for q in aff0 if add_evidence(q)];scaled=[q for q in scaled0 if add_evidence(q)]
rng=random.Random(45509);sel=[];counts=Counter()
def can_add(q):
 n,lab=q['view'],q['status']
 if counts[lab]>=36:return False
 sig=(n,json.dumps(q['weights'],sort_keys=True))
 if any((x['view'],json.dumps(x['weights'],sort_keys=True))==sig for x in sel):return False
 if any(x['view']==n and np.linalg.norm(np.asarray(x['uv_gt'])-q['uv_gt'])<7 for x in sel):return False
 return True
def add(q):
 sel.append(q);counts[q['status']]+=1
 for n in [q['view'],(q['view'],q['status'])]:counts[n]+=1
rng.shuffle(aff)
for q in sorted(aff,key=lambda q:-q['oracle_sparse_nearest_error']):
 if can_add(q):add(q)
rng.shuffle(scaled)
for n in TT:
 if n=='reference':continue
 for lab in ['front','occluded']:
  for q in sorted([z for z in scaled if z['view']==n and z['status']==lab],key=lambda z:-z['oracle_sparse_nearest_error']):
   if counts[(n,lab)]>=5:break
   if can_add(q):add(q)
for q in sorted(scaled,key=lambda q:-q['oracle_sparse_nearest_error']):
 if can_add(q):add(q)
 if len(sel)>=72:break
assert len(sel)==72 and counts['front']==counts['occluded']==36,counts
rng.shuffle(sel);queries=[];gold={};rgb_answer={}
for i,q in enumerate(sel,1):
 key=f'Q{i:02d}';q['id']=key;queries.append({'id':key,'view':q['view'],'weights':q['weights']});gold[key]={'status':q['status'],'pixel':q['uv_gt'],'surface_depth':q['surface_gt'],'clearance':q['clearance_gt'],'surface_point':q['surface_point_gt']}
 # Computed independently using RGB-only geometry and photometric sweep, not copied from measured values.
 p=q['rgb'];rgb_answer[key]={'status':'front' if p['clearance']>0 else 'occluded','pixel':p['uv'],'surface_depth':p['surface'],'clearance':p['clearance'],'surface_point':q['surface_point_rgb']}
(asset/'queries.json').write_text(json.dumps(queries,indent=2))
Path('package/tests/gt.json').write_text(json.dumps({'answers':gold,'tolerance':tol},indent=2));Path('package/solution/reference.json').write_text(json.dumps(gold,indent=2))
evidence={'points':pts,'frames':{n:b[4] for n,b in frames.items()},'poses_gt':{n:[R.tolist(),t.tolist()] for n,(R,t) in TG.items()},'normalizing_depth_m':float(s),'fused_depths':spreads,'selected_queries':sel,'tolerances':tol,'candidate_summary':{'affine_pool':len(aff),'mixed_pool':len(scaled),'selected':len(sel),'selected_front':counts['front'],'selected_occluded':counts['occluded'],'oracle_sparse_nearest_failures':int(sum(q['oracle_sparse_nearest_error']>tol['surface_depth'] for q in sel))}}
Path('package/tests/evidence.json').write_text(json.dumps(evidence,indent=2));Path('rgb-only-answer.json').write_text(json.dumps(rgb_answer,indent=2))
print('selected',len(sel),counts,'affine',sum(abs(sum(q['weights'].values())-1)<1e-8 for q in sel),'sparse nearest errors',sum(q['oracle_sparse_nearest_error']>tol['surface_depth'] for q in sel),'minimum clearance',min(abs(q['clearance_gt']) for q in sel),'max RGB hit error',max(q['rgb_hit_error'] for q in sel),flush=True)
