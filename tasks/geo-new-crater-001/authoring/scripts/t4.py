# cross-illumination registration of each candidate image to the matched-light after image (gives the truth position) 
from nac import *
import glob
cv2.setNumThreads(4)
N=2400;HALF=1200
def energy(x,s1=1.5,s2=4,s3=5):
    x=np.float32(np.nan_to_num(x));ok=np.float32(x>0)
    lp=cv2.GaussianBlur(x,(0,0),40)/np.maximum(cv2.GaussianBlur(ok,(0,0),40),.05)
    x=np.where(ok>0,x/np.maximum(lp,1),1)
    b=cv2.GaussianBlur(x,(0,0),s1)-cv2.GaussianBlur(x,(0,0),s2)
    e=np.sqrt(cv2.GaussianBlur(b*b,(0,0),s3)+1e-9)
    e=np.log(e);e-=cv2.GaussianBlur(e,(0,0),40)
    return np.where(cv2.erode(np.uint8(ok),np.ones((31,31)))>0,e,0).astype(np.float32)
def pc(a,b):
    w=cv2.createHanningWindow(a.shape[::-1],cv2.CV_32F)
    fa=np.fft.rfft2(a*w);fb=np.fft.rfft2(b*w);c=fb*np.conj(fa)
    # normalised xcorr (not pure phase)
    r=np.fft.irfft2(c/ (np.abs(c)**.6+1e-9),a.shape);r=cv2.GaussianBlur(np.float32(np.fft.fftshift(r)),(0,0),1.5)
    y,x=np.unravel_index(r.argmax(),r.shape);z=(r[y,x]-r.mean())/r.std()
    return x-a.shape[1]//2,y-a.shape[0]//2,z
def xreg(ref,mov):
    """affine 2x3 ref px->mov px"""
    ea,eb=energy(ref),energy(mov)
    dx,dy,z=pc(ea,eb)
    A=np.array([[1,0,dx],[0,1,dy]],float)
    n=0
    for T,st in ((800,400),(500,250),(400,200)):
        eb2=cv2.warpAffine(eb,A,ea.shape[::-1],flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP)
        P,Q=[],[]
        for y in range(0,N-T+1,st):
            for x in range(0,N-T+1,st):
                a,b=ea[y:y+T,x:x+T],eb2[y:y+T,x:x+T]
                if (a==0).mean()>.3 or (b==0).mean()>.3:continue
                u,v,zz=pc(a,b)
                if zz>9 and abs(u)<T/8 and abs(v)<T/8:
                    p=np.array([x+T/2,y+T/2]);P.append(p);Q.append(A[:,:2]@(p+[u,v])+A[:,2])
        if len(P)<6:continue
        P,Q=np.float32(P),np.float32(Q)
        A2,inl=cv2.estimateAffine2D(P,Q,method=cv2.RANSAC,ransacReprojThreshold=6)
        if A2 is not None:A=A2;n=int(inl.sum());tot=len(P);rms=np.sqrt(((P@A[:,:2].T+A[:,2]-Q)[inl[:,0]>0]**2).sum(1).mean())
    return A,z,(n,tot,round(float(rms),2)) if n else (0,0,0)
if __name__=='__main__':
    ids=[int(q) for q in sys.argv[1].split(',')]
    pk={}
    pk=json.load(open('pk.json'))
    S=json.load(open('sel.json'))
    for i in ids:
        m=meta(i);A0=ortho(i,m[C[i][3]],1.,HALF);px,py=pk[str(i)][0]+HALF-1000,pk[str(i)][1]+HALF-1000
        res={}
        for k in sorted({s[1] for s in S if s[0]==i}|{s[2] for s in S if s[0]==i}):
            try:
                X=ortho(i,m[k],1.,HALF);A,z,q=xreg(A0,X)
                t=A[:,:2]@np.array([px,py])+A[:,2]
                Y=cv2.warpAffine(np.nan_to_num(X),A,(N,N),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP)
                np.savez_compressed(f'out/{i:03d}_{k}_reg.npz',Y=Y.astype(np.float32),A=A)
                role='B' if any(s[0]==i and s[1]==k for s in S) else 'A'
                zz,az=suninfo(*C[i][:2],m[k])
                print(i,k,role,f'inc{zz:.0f} az{az:.0f} res{m[k]["res"]:.2f}','z',round(float(z),1),q,'shift',A[:,2].round(),flush=True)
                res[k]=[role,A.tolist(),float(z),q,round(zz),round(az),m[k]['res']]
            except Exception as e:print(i,k,'ERR',repr(e)[:200],flush=True)
        json.dump(res,open(f'out/x_{i}.json','w'))
