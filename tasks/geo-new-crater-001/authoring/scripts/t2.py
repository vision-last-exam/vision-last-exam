from nac import *
import sys;cv2.setNumThreads(6)
def reg(ref,mov,model='h'):
    """return H mapping ref px -> mov px, SIFT based"""
    s=cv2.SIFT_create(12000,contrastThreshold=0.01)
    k1,d1=s.detectAndCompute(ref,None);k2,d2=s.detectAndCompute(mov,None)
    m=cv2.BFMatcher().knnMatch(d1,d2,k=2);g=[a for a,b in m if a.distance<.8*b.distance]
    p1=np.float32([k1[a.queryIdx].pt for a in g]);p2=np.float32([k2[a.trainIdx].pt for a in g])
    H,inl=cv2.findHomography(p1,p2,cv2.USAC_MAGSAC,3,maxIters=20000,confidence=.9999)
    return H,int(inl.sum()),len(g)
if __name__=='__main__':
    ids=[int(q) for q in sys.argv[1].split(',')];lo=ids[0];hi=ids[-1];res={}
    for i in ids:
        try:
            m=meta(i);ob,oa=m[C[i][2]],m[C[i][3]]
            g=1.0
            B=ortho(i,ob,g,1000);A=ortho(i,oa,g,1000)
            a8,b8=u8(A),u8(B)
            H,ni,ng=reg(a8,b8)
            Bw=cv2.warpPerspective(np.nan_to_num(B),H,A.shape[::-1],flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP)
            va=cv2.erode(np.uint8(np.nan_to_num(A)>0),np.ones((61,61)));vb=cv2.erode(np.uint8(Bw>0),np.ones((61,61)))
            f=cv2.DISOpticalFlow_create(1);f.setFinestScale(1);fl=f.calc(cv2.GaussianBlur(a8,(0,0),1),cv2.GaussianBlur(u8(Bw),(0,0),1),None)
            fl=cv2.GaussianBlur(fl,(0,0),12)
            yy,xx=np.mgrid[:A.shape[0],:A.shape[1]].astype(np.float32)
            Bw=cv2.remap(Bw,xx+fl[...,0],yy+fl[...,1],cv2.INTER_CUBIC)
            ok=np.isfinite(A)&(A>0)&(Bw>0)
            A0=np.nan_to_num(A)
            R=np.where(ok,A0/np.maximum(Bw,1),np.nan)
            med=np.nanmedian(R);r=np.nan_to_num(np.log(np.clip(np.nan_to_num(R/med,nan=1),.3,3)))
            sm=cv2.GaussianBlur(np.float32(r),(0,0),4);sm-=cv2.GaussianBlur(sm,(0,0),60)
            e=cv2.erode(np.uint8(ok),np.ones((41,41)));e=e*va*vb*np.uint8(np.hypot(xx-1000,yy-1000)<350)
            sc=np.abs(sm)*e;sd=np.std(sm[e>0])
            y,x=np.unravel_index(sc.argmax(),sc.shape)
            print(i,C[i][4],'inl',ni,ng,'peak',x,y,'z',round(sc[y,x]/sd,1),'off(m)',round(float(np.hypot(x-1000,y-1000)*g)),flush=True)
            # refine with small-scale
            res[i]=[int(x),int(y),float(sc[y,x]/sd)]
            np.savez_compressed(f'out/{i:03d}_m.npz',A=A0.astype(np.float32),B=Bw.astype(np.float32),r=r.astype(np.float32))
            def crop(z,h,l=None):
                z=cv2.copyMakeBorder(np.float32(z),h,h,h,h,cv2.BORDER_REFLECT)[y:y+2*h,x:x+2*h]
                return cv2.resize(u8(z-z.min()+1,.3,99.7),(400,400),interpolation=cv2.INTER_CUBIC)
            row=np.hstack([crop(Bw,150),crop(A0,150),crop(np.exp(r),150),crop(Bw,40),crop(A0,40)])
            cv2.putText(row,f"{i} d={C[i][4]:.1f}m z{res[i][2]:.0f}",(5,25),0,.8,255,2)
            cv2.imwrite(f'out/{i:03d}_m.png',row)
        except Exception as e:print(i,'ERR',repr(e)[:200],flush=True)
    json.dump(res,open(f'out/m_{lo}_{hi}.json','w'))
