"""Build exact-pipeline heart+wide inputs for ALL 2773 DGX cache_all images.
Saves prep/Xw.npy, prep/Xh.npy (float16 N,256,256), prep/meta.npz.
Sorted by stage (HH19 first), egg, sub(main before lowq), img."""
import os, glob, json, time
import numpy as np, torch, torch.nn.functional as F
BASE='/home/antares/sexing_vle_sprint'
CACHE=BASE+'/cache_all'; OUT=BASE+'/prep'; os.makedirs(OUT,exist_ok=True)
files=glob.glob(CACHE+'/*.npz')
rows=[]; Hh=[]
for f in files:
    z=np.load(f)
    stage=str(z['stage']); sub=str(z['sub']); img=int(z['img']); egg=int(z['egg']); gt=int(z['gt']); grade=int(z['grade']); real=int(z['real'])
    rows.append(dict(file=f,stage=stage,sub=sub,img=img,egg=egg,gt=gt,grade=grade,real=real))
rows.sort(key=lambda r:(0 if r['stage']=='HH19' else 1, r['egg'], 0 if r['sub']=='main' else 1, r['img']))
print('rows',len(rows),{s:sum(r['stage']==s for r in rows) for s in ['HH19','HH25']},flush=True)
N=len(rows)
W=np.zeros((N,256,256),np.float16); H=np.zeros((N,256,256),np.float16)
t0=time.time()
# per stage heart: torch avg_pool batches to mirror F.avg_pool2d(H,2)
for st in ['HH19','HH25']:
    ii=[i for i,r in enumerate(rows) if r['stage']==st]
    for k,i in enumerate(ii):
        z=np.load(rows[i]['file'])
        h=z['h512'].astype(np.float32)
        hp=F.avg_pool2d(torch.from_numpy(h)[None,None],2)[0,0].numpy()
        q=np.quantile(hp[hp>0][::5],0.75) if (hp>0).any() else 1.0
        H[i]=np.clip(hp/q,0,4)/4
        # wide
        d=z['d256'].astype(np.float32); cy,cx=z['heart']
        yd=int(round(float(cy)*256/3000)); xd=int(round(float(cx)*256/3000))-6
        P=np.zeros((512,592),np.float32); P[128:384,128:464]=d
        c=P[yd:yd+256,xd:xd+256]
        qw=np.quantile(c[c>0][::5],0.75) if (c>0).any() else 1.0
        W[i]=np.clip(c/qw,0,4)/4
        if k%200==0: print(st,k,'/',len(ii),round(time.time()-t0,1),flush=True)
    print('built',st,round(time.time()-t0,1),flush=True)
np.save(BASE+'/prep/Xw.npy',W); np.save(BASE+'/prep/Xh.npy',H)
np.savez_compressed(BASE+'/prep/meta.npz',egg=np.array([r['egg'] for r in rows]),y=np.array([r['gt'] for r in rows]),
    stage=np.array([r['stage'] for r in rows]),sub=np.array([r['sub'] for r in rows]),img=np.array([r['img'] for r in rows]),
    grade=np.array([r['grade'] for r in rows]),real=np.array([r['real'] for r in rows]))
print('saved',W.shape,H.shape,'time',round(time.time()-t0,1),flush=True)
