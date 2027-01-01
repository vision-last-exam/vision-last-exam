from nac import *
from t2 import reg
from t4 import xreg,N,HALF
from concurrent.futures import ProcessPoolExecutor
i=56;m=meta(i);X=json.load(open("out/x_56.json"));ref=C[i][3];Aa=np.vstack([X["M1421642538R"][1],[0,0,1]])
ks=["M187678002L","M192381543L","M192395843L","M1098280460R","M1100638376R","M1105352882L","M1123021534L","M1123035760L","M1148940061L","M1177194356L","M1184263039R","M1327730801R","M1421642538R"]
P={"cand":(452.5+109,1454+328),"truth":(1111.3+109,901.7+328)}
def one(k):
    cv2.setNumThreads(6)
    R0=ortho(i,m[ref],1.,HALF);o=ortho(i,m[k],1.,HALF);out={}
    if k==ref:A=np.eye(3);q="ref"
    elif k in X:A=np.vstack([X[k][1],[0,0,1]]);q="x"
    else:
        A,z,q=xreg(R0,o);A=np.vstack([A,[0,0,1]])
    for n,p in P.items():
        r=np.linalg.inv(Aa)@np.array([*p,1.]);v=A@r;M=A[:2,:2]@np.linalg.inv(Aa[:2,:2]);h=45
        W=np.hstack([M,(v[:2]-M@[h,h])[:,None]])
        c=cv2.warpAffine(np.nan_to_num(o),W,(2*h,2*h),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP);out[n]=c
    return k,q,out
if __name__=="__main__":
    with ProcessPoolExecutor(13) as ex:res=list(ex.map(one,ks))
    S=[]
    for k,q,o in res:
        s=suninfo(m[k]) if 0 else ""
        col=[]
        for n in ("cand","truth"):
            c=o[n];t=cv2.resize(u8(c+1),(300,300),interpolation=cv2.INTER_CUBIC) if (c>0).mean()>.3 else np.zeros((300,300),np.uint8)
            cv2.circle(t,(150,150),42,255,1);cv2.putText(t,f"{k}",(4,16),0,.45,255,1);cv2.putText(t,f"{m[k][chr(116)][:10]} inc{m[k][chr(105)+chr(110)+chr(99)]:.0f} {n}",(4,34),0,.42,255,1);col.append(t)
        S.append(np.vstack(col));print(k,q)
    while len(S)%7:S.append(S[0]*0)
    cv2.imwrite("loc3.png",np.vstack([np.hstack(S[:7]),np.hstack(S[7:])]))
