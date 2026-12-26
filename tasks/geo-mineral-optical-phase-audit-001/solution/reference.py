#!/usr/bin/env python3
"""Image-only independent cross-check of mineral-class identities. Neither source masks nor GT are read."""
import numpy as np,json,sys
from pathlib import Path
from PIL import Image
from sklearn.ensemble import RandomForestClassifier
from sklearn.neighbors import KNeighborsClassifier
from sklearn.preprocessing import RobustScaler
from scipy.spatial.distance import cdist
def features(images,pts):
    n=len(pts); A=[]; B=[]; P=[]; X=[]
    theta=np.arange(6)*np.pi/3
    for x,y in pts:
        # pixel patch at native scale
        q=images[:,y-17:y+18,x-17:x+18].astype('float32')/255.0
        ppl=q[0]; xp=q[1:7]
        mean=q.mean(axis=(1,2)); std=q.std(axis=(1,2))
        # angle resolved per-channel moments plus harmonic and variation
        l=(xp@np.array([.299,.587,.114],np.float32))
        u=(l*np.cos(theta)[:,None,None]).mean(axis=0)
        v=(l*np.sin(theta)[:,None,None]).mean(axis=0)
        amin=l.min(axis=0); amax=l.max(axis=0); amean=l.mean(axis=0); amp=np.sqrt(u*u+v*v)
        cs=np.stack([amean,amin,amax,amp,u,v,amp/(amean+.06)],-1)
        grad=np.abs(np.diff(q,axis=1)).mean(axis=(1,2))+np.abs(np.diff(q,axis=2)).mean(axis=(1,2))
        aa=np.r_[mean.ravel(),std.ravel(),grad.ravel(),cs.mean(axis=(0,1)),cs.std(axis=(0,1))]
        # independently computed robust rank distributions on different 23px window
        t=q[:,6:-6,6:-6]; z=t[1:7]
        # distribution of optical envelope rather than absolute rotation orientation
        hi=z.max(axis=0); lo=z.min(axis=0); mid=z.mean(axis=0)
        ratio=(hi-lo)/(hi+.08)
        # robust shape and saturation features across all XPL frames, plus polarization stable texture
        chrom=hi/(hi.sum(axis=-1,keepdims=True)+.05)
        qq=np.concatenate([t[0],hi,lo,mid,ratio,chrom],axis=-1)
        bb=np.r_[np.quantile(qq.reshape(-1,qq.shape[-1]),[.15,.35,.5,.65,.85],axis=0).ravel(),
                 np.quantile(cs[6:-6,6:-6].reshape(-1,cs.shape[-1]),[.1,.5,.9],axis=0).ravel(),
                 np.quantile(t.reshape(8,-1,3),[.2,.5,.8],axis=1).ravel()]
        A.append(aa);B.append(bb)
        P.append(np.r_[mean[0],std[0],grad[0],np.quantile(t[0].reshape(-1,3),[.1,.5,.9],axis=0).ravel()])
        X.append(np.r_[mean[1],std[1],grad[1],np.quantile(t[1].reshape(-1,3),[.1,.5,.9],axis=0).ravel()])
    return [np.asarray(v) for v in (A,B,P,X)]


root=Path(sys.argv[1]); dest=Path(sys.argv[2]); G=json.loads((root/'field_points.json').read_text())
out={}; audit={}
for field in G['fields']:
    code=field['field']; p=root/code
    images=np.stack([np.asarray(Image.open(p/f).convert('RGB')) for f in ['ppl.jpg','xpl_000.jpg','xpl_015.jpg','xpl_030.jpg','xpl_045.jpg','xpl_060.jpg','xpl_075.jpg','xpl_090.jpg']])
    labels={'pyroxene':2,'plagioclase':3,'alkali_feldspar':4,'quartz':5}; names={i:n for n,i in labels.items()}
    train=np.asarray([[r['x'],r['y']] for r in field['anchors']]); tl=np.asarray([labels[r['mineral']] for r in field['anchors']]); queries=np.asarray([[r['x'],r['y']] for r in field['queries']])
    tt=features(images,train); qq=features(images,queries)
    rf=RandomForestClassifier(n_estimators=250,max_features='sqrt',class_weight='balanced',min_samples_leaf=2,n_jobs=3,random_state=303).fit(tt[0],tl)
    p1=rf.predict_proba(qq[0]); c1=rf.classes_[p1.argmax(1)]
    sm=RobustScaler(quantile_range=(20,80)).fit(tt[1]); sm.scale_=np.maximum(sm.scale_,.02)
    nn=KNeighborsClassifier(n_neighbors=5,weights='distance').fit(sm.transform(tt[1]),tl)
    p2=nn.predict_proba(sm.transform(qq[1])); c2=nn.classes_[p2.argmax(1)]
    if not np.array_equal(c1,c2):
        raise RuntimeError(f'{code}: independent optical classifiers disagree')
    base=[]
    for j in (2,3):
        r=RandomForestClassifier(n_estimators=150,min_samples_leaf=2,class_weight='balanced',random_state=303,n_jobs=3).fit(tt[j],tl)
        base.append(r.predict(qq[j]))
    spatial=tl[np.argmin(cdist(queries,train),axis=1)]
    marg1=np.sort(p1,axis=1)[:,-1]-np.sort(p1,axis=1)[:,-2]; marg2=np.sort(p2,axis=1)[:,-1]-np.sort(p2,axis=1)[:,-2]
    for k,r in enumerate(field['queries']):
        out[r['id']]=names[int(c1[k])]
        audit[r['id']]={'moment_rf':out[r['id']],'quantile_knn':names[int(c2[k])],
             'ppl_only':names[int(base[0][k])],'xpl0_only':names[int(base[1][k])],
             'nearest_xy':names[int(spatial[k])],'rf_margin':float(marg1[k]),'knn_margin':float(marg2[k])}
    print(code,': classifiers agree',len(c1),'/',len(c1),flush=True)
dest.write_text(json.dumps(out,indent=2)+'\n')
if len(sys.argv)>3:
    Path(sys.argv[3]).write_text(json.dumps(audit,indent=2)+'\n')
