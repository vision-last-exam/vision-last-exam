# second-new-crater check: same-light pairs P (early) / Q (late), ratio map brought into the delivered crop frame
from nac import *
from t2 import reg
from t4 import xreg,N,HALF
i=int(sys.argv[1]);t=json.load(open(f'fin11/{i:03d}.json'));w=t['w'];X=json.load(open(f'out/x_{i}.json'));m=meta(i);fx=[0,0];tr=np.array(t['xy'])+fx
Aa=np.vstack([X[t['after']][1],[0,0,1]]);T0=np.array([[1,0,t['x0']],[0,1,t['y0']],[0,0,1.]]);A0=ortho(i,m[C[i][3]],1.,HALF)
import datetime as dt
D=lambda k:dt.date.fromisoformat(m[k]['t'][:10]).toordinal();t0,t1=D(t['before']),D(t['after'])
U=np.zeros((w,w),np.uint8);F=U.copy();E=np.zeros((w,w),np.float32);rows=[];res=[]
for _,p,q in json.load(open('slpairs.json'))[str(i)]:
    try:
        P,Q=ortho(i,m[p],1.,HALF),ortho(i,m[q],1.,HALF)
        if q in X and X[q][3][0]>0:Aq=np.array(X[q][1]);how='x'
        elif q==C[i][3]:Aq=np.eye(3)[:2];how='ref'
        else:Aq,z,qq=xreg(A0,Q);how=f'reg{qq}'
        G=np.vstack([Aq,[0,0,1]])@np.linalg.inv(Aa)@T0   # crop px -> Q px
        warp=lambda im,H:cv2.warpPerspective(np.nan_to_num(im),H,(w,w),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP)
        Hq,ni,ng=reg(u8(Q),u8(P))                         # Q px -> P px
        q1,p1=warp(Q,G),warp(P,Hq@G)
        ok=cv2.erode(np.uint8((q1>0)&(p1>0)),np.ones((15,15)))
        f=cv2.DISOpticalFlow_create(1);f.setFinestScale(1);fl=f.calc(cv2.GaussianBlur(u8(q1+1),(0,0),1),cv2.GaussianBlur(u8(p1+1),(0,0),1),None);fl=cv2.GaussianBlur(np.clip(fl,-15,15),(0,0),12)
        yy,xx=np.mgrid[:w,:w].astype(np.float32);p2=cv2.remap(p1,xx+fl[...,0],yy+fl[...,1],cv2.INTER_CUBIC)
        r=np.log(np.clip(q1/np.maximum(p2,1),.2,5))*ok;r-=np.median(r[ok>0]) if ok.any() else 0;r=np.float32(r*ok)
        cc=np.corrcoef(cv2.GaussianBlur(q1,(0,0),2)[ok>0],cv2.GaussianBlur(p2,(0,0),2)[ok>0])[0,1]
        sp=max(0,min(D(q),t1)-max(D(p),t0))/(t1-t0)
        S=np.max([np.abs(cv2.GaussianBlur(r,(0,0),s)-cv2.GaussianBlur(r,(0,0),4*s)) for s in (2.5,5)],0)*cv2.erode(ok,np.ones((9,9)));okp=np.pad(cv2.erode(np.uint8((q1>0)&(p2>0)),np.ones((3,3))),1);inn=cv2.erode(okp,np.ones((57,57)),borderValue=0)[1:-1,1:-1];S*=inn;S/=S[inn>0].std()+1e-9
        x,y=np.round(tr).astype(int);zt=float(S[max(0,y-12):y+13,max(0,x-12):x+13].max()) if ok[y,x] else None
        good=ni>=30 and cc>.5
        if good:
            U|=ok
            if sp>=.8:F|=ok
            E=np.maximum(E,ok*np.float32(sp))
        S2=S.copy();S2[max(0,y-25):y+26,max(0,x-25):x+26]=0;pk=[];tiles=[]
        def tile(cx,cy,lab):
            out=[]
            for im in (p2,q1):
                c=cv2.getRectSubPix(np.float32(im),(60,60),(float(cx),float(cy)));out.append(cv2.resize(u8(c+1),(150,150),interpolation=cv2.INTER_CUBIC))
            cv2.putText(out[0],lab,(3,16),0,.45,255,1);return np.hstack(out+[np.zeros((150,4),np.uint8)])
        tiles.append(tile(x,y,f'{i} T {sp:.2f}'))
        for _k in range(9):
            y2,x2=np.unravel_index(S2.argmax(),S2.shape);pk.append((int(x2),int(y2),round(float(S2[y2,x2]),1)));tiles.append(tile(x2,y2,f'{x2},{y2}'));S2[max(0,y2-25):y2+26,max(0,x2-25):x2+26]=0
        rows.append(np.hstack(tiles));res.append(dict(early=p,late=q,date_early=m[p]['t'][:10],date_late=m[q]['t'][:10],span=round(sp,2),cover=round(float(ok.mean()),3),inliers=ni,corr=round(float(cc),2),used=bool(good),z_truth=zt and round(zt,1),peaks=pk))
        print(i,p,q,how,'inl',ni,'cc',round(float(cc),2),'span',round(sp,2),'cover',round(float(ok.mean()),2),'z_truth',zt and round(zt,1),'others',[k[2] for k in pk],flush=True)
    except Exception as e:print(i,p,q,'ERR',repr(e)[:150],flush=True)
json.dump(dict(id=i,cover_any=round(float(U.mean()),3),cover_span80=round(float(F.mean()),3),mean_span=round(float(E.mean()),3),pairs=res),open(f'fin11/sl_{i:03d}.json','w'))
print(i,'UNION any',round(float(U.mean()),3),'span>=0.8',round(float(F.mean()),3),'mean interval share',round(float(E.mean()),3),flush=True)
if rows:cv2.imwrite(f'fin11/sl_{i:03d}.png',np.vstack(rows))
