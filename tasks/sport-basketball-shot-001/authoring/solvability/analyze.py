from pathlib import Path
import json,csv
import numpy as np
from PIL import Image,ImageDraw
root=Path(__file__).parent
rough=json.load(open(root/'seed_tracks.json'))
rows=list(csv.DictReader(open(root/'timestamps.csv')))
rims=[(285,124),(218,145),(285,124),(260,97),(262,176),(263,176)]
tracks=[]
for si,tr0 in enumerate(rough):
 tr0=np.array(tr0);tr=[];seen=set()
 for row in rows:
  try:t=float(row['actual']);i=int(row['index'])
  except:continue
  if t in seen or not tr0[0,0]<=t<=tr0[-1,0]:continue
  seen.add(t)
  a=np.array(Image.open(root/f'input_frames/{i:04d}.png').resize((480,270)))
  px=np.interp(t,tr0[:,0],tr0[:,1]);py=np.interp(t,tr0[:,0],tr0[:,2]);x0=max(0,int(px-14));y0=max(0,int(py-14));b=a[y0:int(py+15),x0:int(px+15)].astype(float)
  if si<4:m=b.max(axis=2)<65
  else:m=(b[:,:,0]>b[:,:,1]*1.25)&(b[:,:,1]>b[:,:,2]*1.15)&(b[:,:,0]<180)&(b[:,:,1]<110)
  yy,xx=np.where(m)
  if len(xx)<6:continue
  tr.append([t,float(xx.mean()+x0),float(yy.mean()+y0),len(xx)])
 tracks.append(tr)
json.dump(tracks,open(root/'measured_tracks.json','w'),indent=2)
# Two projected trajectory families: affine quadratic and a restricted perspective rational.
# Neither is calibrated to the physical rim plane.
rng=np.random.default_rng(20261228)
results=[]
def fit(tr,kind):
 t=tr[:,0]-tr[0,0];x,y=tr[:,1:3].T
 if kind=='quadratic':return (np.polyfit(t,x,2),np.polyfit(t,y,2))
 A=[];v=[]
 for tt,xx,yy in zip(t,x,y):
  A.extend([[1,tt,0,0,0,-tt*xx],[0,0,1,tt,tt*tt,-tt*yy]]);v.extend([xx,yy])
 return np.linalg.lstsq(A,v,rcond=None)[0]
def predict(p,kind,t):
 if kind=='quadratic':return np.stack([np.polyval(p[0],t),np.polyval(p[1],t)],axis=-1)
 e,f,a,b,c,d=p;return np.stack([(e+f*t)/(1+d*t),(a+b*t+c*t*t)/(1+d*t)],axis=-1)
def crossing(p,kind,rimy):
 if kind=='quadratic':r=np.roots(p[1]-[0,0,rimy])
 else:
  e,f,a,b,c,d=p;r=np.roots([c,b-rimy*d,a-rimy])
 r=[float(q.real) for q in r if abs(q.imag)<1e-7 and q.real>0]
 if not r:return None
 return float(predict(p,kind,max(r))[0])
for si,tr in enumerate(tracks):
 tr=np.array(tr);out={'shot':si+1,'n':len(tr),'time_range':tr[[0,-1],0].tolist(),'rim_center_approx_480px':rims[si],'models':{}}
 for kind in ['quadratic','rational']:
  p=fit(tr,kind);pred=predict(p,kind,tr[:,0]-tr[0,0]);rmse=float(np.sqrt(np.mean((pred-tr[:,1:3])**2)))
  samples=[]
  for j in range(1000):
   z=tr.copy();z[:,1:3]+=rng.uniform(-.75,.75,z[:,1:3].shape);rp=rims[si][1]+rng.uniform(-1,1)
   val=crossing(fit(z,kind),kind,rp)
   if val is not None and abs(val)<2000:samples.append(val)
  out['models'][kind]={'rmse_pixels':rmse,'crossing_x':crossing(p,kind,rims[si][1]),'sensitivity_2.5_97.5_percentiles':np.percentile(samples,[2.5,97.5]).tolist()}
 results.append(out)
json.dump(results,open(root/'fit_sensitivity.json','w'),indent=2)
print(json.dumps(results,indent=2))
