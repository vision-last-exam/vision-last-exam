import numpy as np,cv2,sys,json
W='./'
T=np.load(W+'traj.npy') # id,frame,time,LX,LY,len,wid,cls,vel,lane
E={2:((347,310,270),(217,165,108)),3:((297,290,280),(203,185,165)),4:((350,343,345),(225,222,220)),5:((322,330,342),(165,183,200)),6:((318,318,322),(150,165,190)),7:((378,380,382),(213,228,248)),8:((355,353,380),(207,228,260))}
by={}
for r in T: by.setdefault(int(r[1]),[]).append(r)
by={k:np.array(v) for k,v in by.items()}
def fg(V,bg,i):
    d=np.abs(V[i].astype(int)-bg).max(2)>38
    return d
def feats(x,y): x=(x-320)/320;y=(y-240)/240;return np.stack([np.ones_like(x),x,y,x*y,x*x,y*y,x*x*y,x**3],1)
def feats2(LX,LY,Y0,S): a=(LX-30)/30;b=(LY-Y0)/S;return np.stack([np.ones_like(a),a,b,a*b,b*b,a*a,b*b*a,b**3],1)
def run(c):
    V=np.load(W+f'v{c}.npy',mmap_mode='r');bg=cv2.imread(W+f'bg{c}.png')[:,:,::-1].astype(int);n=len(V)
    fr=[i for i in range(300,n-50,max(1,(n-400)//60))];F=[fg(V,bg,i) for i in fr]
    B=[np.polyfit([0,320,640],e,2) for e in E[c]]
    def rowf(x,LX): b=np.polyval(B[0],x);t=np.polyval(B[1],x);return b+(t-b)*LX/60
    best=None
    for s in np.arange(.28,.5,.02):
        for Y0 in np.arange(60,2150,4):
            for off in (0,):
                h=m=0
                for i,f in zip(fr[::3],F[::3]):
                    r=by.get(i+off)
                    if r is None: continue
                    x=320-(r[:,4]-r[:,5]/2-Y0)/s;k=(x>20)&(x<620)
                    if not k.any(): continue
                    x=x[k];y=rowf(x,r[k,3]);ok=(y>2)&(y<478)
                    h+=f[y[ok].astype(int),x[ok].astype(int)].sum();m+=ok.sum()
                    g=x+ 12/s;q=ok&(g<638);h-=.6*f[y[q].astype(int),g[q].astype(int)].sum()
                if m>60 and (best is None or h/m>best[0]): best=(h/m,s,Y0,m)
    sc,s,Y0,m=best;print(c,'init',best,flush=True);S=100
    # ICP: road->image poly
    P=None
    for it in range(8):
        A=[];Bx=[]
        for i,f in zip(fr,F):
            r=by.get(i)
            if r is None: continue
            k=(abs(r[:,4]-Y0)<s*335);r=r[k]
            LY=r[:,4]-r[:,5]/2
            if P is None: x=320-(LY-Y0)/s;y=rowf(x,r[:,3])
            else: p=feats2(r[:,3],LY,Y0,S)@P;x,y=p[:,0],p[:,1]
            g=cv2.morphologyEx(f.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((5,9)));g=cv2.morphologyEx(g,cv2.MORPH_OPEN,np.ones((4,6)))
            N,L,st,ce=cv2.connectedComponentsWithStats(g);ok=(st[:,4]>250)&(st[:,4]<3500)&(st[:,0]>1)&(st[:,0]+st[:,2]<639);ok[0]=False;ce=ce[ok]
            if not len(ce): continue
            d=np.hypot(x[:,None]-ce[None,:,0],y[:,None]-ce[None,:,1]);j=d.argmin(1);R=max(7,25-3*it)
            for a in range(len(r)):
                if d[a,j[a]]<R and d[:,j[a]].argmin()==a: A.append((r[a,3],LY[a]));Bx.append(ce[j[a]])
        A=np.array(A);Bx=np.array(Bx);P=np.linalg.lstsq(feats2(A[:,0],A[:,1],Y0,S),Bx,rcond=None)[0]
        e=Bx-feats2(A[:,0],A[:,1],Y0,S)@P;print('  ',it,len(A),np.median(abs(e),0).round(2),flush=True)
    Pi=np.linalg.lstsq(feats(Bx[:,0],Bx[:,1]),A,rcond=None)[0]
    q=feats(np.array([0.,320,640]),np.array([np.mean([e[i] for e in E[c]]) for i in range(3)]))@Pi;print('  LY at x=0,320,640',q[:,1].round(0))
    return dict(Y0=float(Y0),S=S,P=P.tolist(),Pi=Pi.tolist())
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor as X
    cs=[int(a) for a in sys.argv[1]]
    with X(7) as p: R=dict(zip(cs,p.map(run,cs)))
    json.dump(R,open(W+'calib.json','w'))
