"""Correlation check on the task images. Needs the USGS 1 m terrain model, which solvers do not get.

For a trial position, each panorama is projected onto the terrain and compared with the map
after local contrast normalisation. Prints where the score peaks within 8 m of the surveyed
position, and how far off the best position on the whole map is (plain-correlation baseline).
"""
import os; os.environ['OPENBLAS_NUM_THREADS']='1'; os.environ['OMP_NUM_THREADS']='1'
import numpy as np,json,cv2,sys; from multiprocessing import Pool
cv2.setNumThreads(1)
import rasterio
from build import crop, ORTHO, SIZE
HERE=os.path.dirname(os.path.abspath(__file__)); TASK=os.path.dirname(HERE); A=os.path.join(TASK,'environment/assets/')
M=cv2.imread(A+'map.png',0).astype(np.float32); DTM=ORTHO.replace('orthoMosaic_25cm_Eqc_latTs0_lon0_first','DTM_MOLAtopography_DeltaGeoid_1m_Eqc_latTs0_lon0_blend40')
CX,CY=json.load(open(os.path.join(HERE,'sources.json')))['map_center_m']; Z=crop(rasterio.open(DTM),CX,CY,SIZE+400,1.)   # 1 m, 200 m margin
def ln(a,s,eps):
    a=a.astype(np.float32); d=a-cv2.GaussianBlur(a,(0,0),s); return d/(np.sqrt(cv2.GaussianBlur(d*d,(0,0),s))+eps)
MB=ln(cv2.GaussianBlur(M,(0,0),2),20,1.)
rr=np.geomspace(5,90,46); th=np.radians(np.arange(0,360,2)); TH,RR=np.meshgrid(th,rr,indexing='ij')
def bil(a,x,y): return cv2.remap(a,x.astype(np.float32),y.astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
def pol(p,mk):
    """pano -> locally normalised"""
    q=ln(cv2.GaussianBlur(p,(0,0),sigmaX=4,sigmaY=1.2),25,3.); return q*mk
def score(a):
    X,Y=a                         # metres from map NW corner
    ex=X+RR*np.sin(TH); ny=Y-RR*np.cos(TH); z=bil(Z,ex+200-.5,ny+200-.5); z0=bil(Z,np.array([[X+200-.5]]),np.array([[Y+200-.5]]))[0,0]
    el=np.degrees(np.arctan2(z-z0-1.95,RR)); mx=np.maximum.accumulate(el,1); vis=el>=mx-.05
    px=(np.degrees(TH)*10-.5)%3600; py=(12-el)*10-.5
    s=bil(Q,px,py); ok=vis&(s!=0)&(py<619)&(py>0); h=bil(MB,ex/.25-.5,ny/.25-.5); inb=(ex>0)&(ny>0)&(ex<500)&(ny<500); ok&=inb
    if ok.sum()<600: return -1
    w=ok*1.; w/=w.sum(); a_=s-(s*w).sum(); b_=h-(h*w).sum(); return (a_*b_*w).sum()/np.sqrt((a_*a_*w).sum()*(b_*b_*w).sum()+1e-9)
def init(q): global Q; Q=q
if __name__=='__main__':
    G=json.load(open(os.path.join(TASK,'tests/gt.json')))['stops']; g=np.arange(20,481,1.); won=0
    for name,(c,r_) in G.items():
        p=cv2.imread(A+name+'.png',0).astype(np.float32); q=pol(p,p>0); tx,ty=c*.25,r_*.25
        with Pool(os.cpu_count(),init,(q,)) as po:
            r=np.array(po.map(score,[(x,y) for y in g for x in g],chunksize=400)).reshape(len(g),len(g))
            ax=np.arange(-8,8.1,.5); f=np.array(po.map(score,[(tx+a,ty+b) for b in ax for a in ax],chunksize=20)).reshape(len(ax),-1)
        i=np.unravel_index(r.argmax(),r.shape); j=np.unravel_index(f.argmax(),f.shape); e=np.hypot(g[i[1]]-tx,g[i[0]]-ty); won+=e<=10
        print(f'{name} local peak {np.hypot(ax[j[1]],ax[j[0]]):.1f} m from survey, best on map {e:.0f} m away, share of map scoring above local peak {100*(r>f.max()).mean():.3f}%',flush=True)
    print('plain correlation places',won,'of',len(G))
