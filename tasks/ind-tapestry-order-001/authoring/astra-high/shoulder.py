"""Position of last pale warp stops beside the first unchanged two-thread step.
python shoulder.py TASK_ROOT
The anchors are post-trial optical observations, not part of the solver or oracle.
All coordinates use the original full-camera rectangle, including resized terminal views.
"""
from pathlib import Path
from itertools import product
from collections import defaultdict
import cv2 as cv,numpy as np,sys,json
from scipy.signal import find_peaks
cv.setNumThreads(1)
root=Path(sys.argv[1])/'environment/assets'
# Vertical scanline y, horizontal roots of eight consecutive bright warps, and the tilt of
# the stationary seam right below the wedge. Each list can be checked directly at native resolution.
anchors={
 'U4':(491,[1116,1122,1127,1132,1138,1143,1148,1154],-.0448),
 'U*':(428,[1103,1108,1113,1118,1123,1128,1133,1139],-.0295),
 'G0':(483,[1272,1277,1283,1289,1294,1300,1306,1312],-.0068),
 'G1':(539,[1173,1179,1185,1191,1197,1203,1208,1215],-.0291),
 'G2':(523,[1253,1257,1263,1269,1274,1280,1286,1292],-.0372),
 'G3':(507,[1064,1070,1075,1081,1087,1092,1098,1104],-.0156),
 'G4':(533,[1190,1195,1201,1207,1213,1219,1225,1231],.0168),
 'G5':(537,[1174,1180,1186,1192,1197,1203,1209,1216],.0333),
 'G6':(531,[1166,1171,1178,1183,1189,1196,1202,1208],.0384),
 'J0':(485,[1185,1190,1195,1200,1205,1210,1216,1221],.0989),
 'J1':(479,[1192,1197,1203,1209,1214,1219,1225,1230],.0968),
 'J2':(507,[1100,1104,1110,1115,1120,1126,1132,1137],.0738),
 'J*':(449,[1107,1111,1116,1121,1126,1132,1137,1142],.0613)}
def exposures(key):
    v=cv.VideoCapture(str(root/(key+'.mp4')),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1])
    f=0
    while True:
        ok,z=v.read()
        if not ok:break
        yield key+str(f),z
        f+=1
    v.release()
    tail=np.zeros((1080,1920,3),'uint8')
    tail[300:840,920:1920]=cv.resize(cv.imread(str(root/(key+'.webp'))),(1000,540),interpolation=cv.INTER_CUBIC)
    yield key+'*',tail
def analyze(img,tag,threshold=150,radius=1.,shift=0.,tilt=0.,blur=0.):
    y,X,slope=anchors[tag];slope+=tilt;ax=np.array(X)
    # Subpixel centering on local bright peaks. Update only within each observed strand.
    intensity=img[:,:,2]
    if blur:intensity=cv.GaussianBlur(intensity,(3,3),blur)
    H=intensity[y-1:y+2,:].mean(0).astype(float)
    index=np.vstack((ax-1,ax,ax+1));v=index[np.argmax(H[index],axis=0),np.arange(len(ax))]
    a,b,c=H[v-1],H[v],H[v+1]
    u=v+np.clip((c-a)/(4*b-2*a-2*c+1.e-8),-.5,.5)+shift
    step=np.arange(0,40,.125)
    centers=u[None,:]-step[:,None]*slope
    ymap=y+step[:,None]+np.zeros_like(centers)
    signal=np.maximum.reduce([cv.remap(intensity,(centers+j).astype('f'),ymap.astype('f'),cv.INTER_LINEAR) for j in np.linspace(-radius,radius,7)]).astype(float)
    stops=np.argmax(signal<threshold,axis=0)
    f=[];e=[]
    for j,k in enumerate(stops):
        if k==0:f.append(float('nan'));e.append(None);continue
        z=np.interp(threshold,[signal[k,j],signal[k-1,j]],step[k:k-2:-1]) if k>1 else step[1]
        f.append(z+y-slope*(u[j]-u[0]))
        e.append([round(u[j]-z*slope,3),round(z+y,3)])
    return np.array(f),e
def tidy(v):return None if not np.isfinite(v) else round(float(v),4)
def detail(img,name):
    y,x,m=anchors[name];f,xy=analyze(img,name)
    runs=[]
    for args in product([135,150,165],[.65,1.,1.35],[-.5,0.,.5],[-.02,0.,.02],[0.,.65]):
        q,_=analyze(img,name,*args)
        runs.append((q[0]-q[1],np.mean(q[2:4])-q[0],np.mean(q[2:4])-q[1]))
    n=np.array(runs)
    return dict(name=name,anchor=[y,x,m],tip_xy=xy,depth_first_minus_second=tidy(f[0]-f[1]),
         step_height_over_first=tidy(f[2:4].mean()-f[0]),step_height_over_second=tidy(f[2:4].mean()-f[1]),
         successive_plateaus=[tidy(j) for j in f[2:].reshape(3,2).mean(1)],n=len(n),robust_bounds=[[tidy(z) for z in val] for val in np.column_stack([np.nanmin(n,0),np.nanmax(n,0)])],
         failures=int((~np.isfinite(n)).any(axis=1).sum()))
if __name__=='__main__':
    checks={tag:detail(im,tag) for k in 'UGJ' for tag,im in exposures(k) if tag in anchors}
    print(json.dumps(checks,indent=2,allow_nan=False))
