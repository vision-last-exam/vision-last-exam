from nac import *
import glob
from t4 import N,HALF
pk={}
for f in glob.glob('out/m_*.json'):pk.update(json.load(open(f)))
OFF=json.load(open('off.json'))
ITEMS=[(5,'M143962466L','M1174720403R'),(10,'M1098309025L','M1508373944R'),(16,'M105141808R','M1318336946R'),(17,'M1097829843R','M1275565972R'),(26,'M191638550L','M1265863761L'),(29,'M1099858862R','M1290512651L'),(37,'M164614162R','M1334131318L'),(46,'M119354365R','M1452216740L'),(49,'M175475826L','M1354337297L'),(56,'M1098280460R','M1421642538R'),(31,'M1098200904L','M1378134154L')]
if __name__=='__main__':
    W=int(sys.argv[1]);rng=np.random.default_rng(72);os.makedirs('media',exist_ok=True);T={}
    for i,b,a in ITEMS:
        m=meta(i);X=json.load(open(f'out/x_{i}.json'))
        A=np.nan_to_num(ortho(i,m[a],1.,HALF));B=np.nan_to_num(ortho(i,m[b],1.,HALF))
        Aa,Ab=np.array(X[a][1]),np.array(X[b][1])
        p=np.array([v+200+w for v,w in zip(pk[str(i)][:2],OFF[str(i)])])
        pa=Aa[:,:2]@p+Aa[:,2];pb=Ab[:,:2]@p+Ab[:,2]
        d=np.round(pb-pa+rng.integers(-15,16,2)).astype(int) # before crop origin = after origin + d
        va=cv2.erode(np.uint8(A>0),np.ones((5,5)));vb=cv2.erode(np.uint8(B>0),np.ones((5,5)))
        vb2=cv2.warpAffine(vb,np.float32([[1,0,d[0]],[0,1,d[1]]]),(N,N),flags=cv2.INTER_NEAREST|cv2.WARP_INVERSE_MAP)
        I=np.pad(np.cumsum(np.cumsum((va&vb2).astype(np.int64),0),1),((1,0),(1,0)))
        w=W
        while w>700:
            c=(I[w:,w:]-I[:-w,w:]-I[w:,:-w]+I[:-w,:-w])>=w*w*.9999
            ys,xs=np.nonzero(c);k=(pa[0]-xs>.08*w)&(pa[0]-xs<.92*w)&(pa[1]-ys>.08*w)&(pa[1]-ys<.92*w)
            if k.any():break
            w-=20
        if not k.any():print(i,'no window');continue
        ys,xs=ys[k],xs[k];j=rng.integers(len(xs));x0,y0=int(xs[j]),int(ys[j])
        ca=A[y0:y0+w,x0:x0+w];cb=B[y0+d[1]:y0+d[1]+w,x0+d[0]:x0+d[0]+w]
        np.savez_compressed(f'media/{i:03d}.npz',A=ca,B=cb,x0=x0,y0=y0,d=d)
        for q,z in (('after',ca),('before',cb)):
            g=u8(z,.3,99.7);g=np.uint8(np.round(g/255*100)/100*255);cv2.imwrite(f'media/{i:03d}_{q}.png',g,[16,9])
        T[i]=dict(xy=[round(float(pa[0]-x0),1),round(float(pa[1]-y0),1)],before_xy=[round(float(pb[0]-x0-d[0]),1),round(float(pb[1]-y0-d[1]),1)],w=w,before=b,after=a,sun_b=[X[b][4],X[b][5]],sun_a=[X[a][4],X[a][5]],d_m=C[i][4])
        print(i,w,T[i]['xy'],[os.path.getsize(f'media/{i:03d}_{q}.png')//1000 for q in('before','after')],flush=True)
    json.dump(T,open('media/truth.json','w'),indent=1)
    rows=[]
    for i in T:
        row=[]
        for q,k in (('before','before_xy'),('after','xy')):
            g=cv2.imread(f'media/{i:03d}_{q}.png',0);x,y=T[i][k];h=20
            M=np.float32([[1/12,0,x-h],[0,1/12,y-h]]);c=cv2.warpAffine(g,M,(480,480),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP)
            c=cv2.normalize(c,None,0,255,cv2.NORM_MINMAX)
            for t in range(0,480,60):cv2.line(c,(t,0),(t,6),255,1);cv2.line(c,(0,t),(6,t),255,1)
            cv2.drawMarker(c,(240,240),255,cv2.MARKER_CROSS,14,1);cv2.putText(c,f'{i}{q[0]}',(8,26),0,.8,255,2);row.append(c)
        rows.append(np.hstack(row+[np.zeros((480,10),np.uint8)]))
    while len(rows)%2:rows.append(rows[0]*0)
    cv2.imwrite('media/zoom.jpg',np.vstack([np.hstack(rows[k:k+2]) for k in range(0,len(rows),2)]),[1,90])
