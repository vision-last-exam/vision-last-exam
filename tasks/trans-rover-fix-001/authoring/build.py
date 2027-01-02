#!/usr/bin/env python3
"""Rebuild map.png, the twelve panoramas and tests/gt.json from NASA and USGS public data.

  python build.py <cache dir> <output dir>      needs numpy, opencv, rasterio and network access

sources.json holds, for every stop, the surveyed longitude and latitude from NASA's
M20_waypoints.json and the Navcam frames with their published CAHVORE camera models.

How the stops were chosen (no image matching was involved): among all stops in the raw
image index up to sol 1499 that have a waypoint and Navcam frames around the circle with
no azimuth gap over 80 degrees, take the 500 m square, on a 50 m grid, that holds the most
stops at least 50 m apart and 40 m inside the edge. All twelve were used. Frames are those
of the sol with the best azimuth coverage.
"""
import json, os, sys, urllib.request
import cv2, numpy as np, rasterio
from rasterio.windows import Window

ORTHO = ("/vsicurl/https://asc-pds-services.s3.us-west-2.amazonaws.com/mosaic/mars2020_trn/HiRISE/"
         "JEZ_hirise_soc_006_orthoMosaic_25cm_Eqc_latTs0_lon0_first.tif")
RM, COS, SIZE, RES = 3396190., np.cos(np.radians(18.46)), 500, .25

def parse(s): 
    p=s.split(';'); v=[np.array([float(x) for x in q.strip().strip('()').split(',')]) for q in p[:7]]
    return v,float(p[7]),float(p[8])
def project(cm,P):
    """CAHVORE 3D->2D. P (...,3) in rover frame (x fwd,y right,z down). returns x,y,front"""
    (C,A,H,V,O,R,E),t,par=parse(cm); lin={1.:1.,2.:0.}.get(t,par)
    d=P-C; om=d@O; l3=d-om[...,None]*O; lam=np.linalg.norm(l3,axis=-1); th=np.arctan2(lam,om)
    for _ in range(12):
        c,s=np.cos(th),np.sin(th); t2=th*th; e=E[0]+E[1]*t2+E[2]*t2*t2
        ups=om*c+lam*s+(1-c)*e-(th-s)*(2*E[1]*th+4*E[2]*th**3)
        th=th-(om*s-lam*c+(th-s)*e)/ups
    chi=th if abs(lin)<1e-9 else (np.sin(lin*th)/lin if lin<0 else np.tan(lin*th)/lin)
    chi=np.maximum(chi,1e-9); mu=R[0]+R[1]*chi**2+R[2]*chi**4
    rp=O*(lam/chi)[...,None]+l3*(1+mu)[...,None]; a=rp@A
    return rp@H/a,rp@V/a,(om>0)&(th<1.2)
def quat(s):
    w,x,y,z=[float(v) for v in s.strip('()').split(',')]
    return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])

def frame(r, cache):
    p = os.path.join(cache, r['id'] + '.png')
    if not os.path.exists(p):
        q = urllib.request.Request(r['url'], headers={'User-Agent': 'Mozilla/5.0'})
        open(p, 'wb').write(urllib.request.urlopen(q, timeout=60).read())
    return cv2.imread(p)

def compose(v, cache, ppd=10,el0=12,el1=-50,H=1.93):
    """level, north-referenced cylindrical panorama: columns azimuth cw from north, rows elevation"""
    az=np.radians((np.arange(360*ppd)+.5)/ppd); el=np.radians(el0-(np.arange((el0-el1)*ppd)+.5)/ppd)
    E,A=np.meshgrid(el,az,indexing='ij'); d=np.stack([np.cos(E)*np.cos(A),np.cos(E)*np.sin(A),-np.sin(E)],-1)  # N,E,D
    rng=np.where(np.sin(-E)>.02,H/np.maximum(np.sin(-E),.02),100.); Q=quat(v[0]['att'])
    mast=Q@np.array([0.72,0.56,-1.93])      # approx mast axis in rover frame -> level frame
    Pl=mast+d*rng[...,None]
    acc=np.zeros(E.shape,np.float32); wt=np.zeros(E.shape,np.float32)
    for r in v:
        im=frame(r, cache); im=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY).astype(np.float32); h,w=im.shape
        x,y,f=project(r['cam'],Pl@quat(r['att'])); x=x-0; y=y-0
        ok=f&(x>2)&(x<w-3)&(y>2)&(y<h-3)
        if ok.sum()<50: continue
        s=cv2.remap(im,x.astype(np.float32),y.astype(np.float32),cv2.INTER_LINEAR)
        ww=np.minimum.reduce([x,w-x,y+40,h-y+40]).clip(0.1,150)**2*ok
        ov=(wt>0)&ok
        g=1.
        if ov.sum()>2000: g=np.median((acc/np.maximum(wt,1e-6))[ov])/max(np.median(s[ov]),1)
        g=np.clip(g,.6,1.6); acc+=s*g*ww; wt+=ww
    return acc/np.maximum(wt,1e-6),wt>0
def crop(ds,cx,cy,size,res):
    n=int(size/res); X=cx-size/2+(np.arange(n)+.5)*res; Y=cy+size/2-(np.arange(n)+.5)*res
    r0,c0=ds.index(X[0]/COS,Y[0]); r1,c1=ds.index(X[-1]/COS,Y[-1]); a=ds.read(1,window=Window(c0-4,r0-4,c1-c0+9,r1-r0+9)).astype(np.float32)
    inv=~ds.transform; u=(inv.a*X/COS+inv.c-.5)-(c0-4); v=(inv.e*Y+inv.f-.5)-(r0-4)
    return cv2.remap(a,*np.meshgrid(u.astype(np.float32),v.astype(np.float32)),cv2.INTER_CUBIC)
def main(cache, out):
    here = os.path.dirname(os.path.abspath(__file__)); S = json.load(open(os.path.join(here, 'sources.json')))
    os.makedirs(cache, exist_ok=True); os.makedirs(out, exist_ok=True); cx, cy = S['map_center_m']; gt = {}
    m = crop(rasterio.open(ORTHO), cx, cy, SIZE, RES); lo, hi = np.percentile(m, .2), np.percentile(m, 99.8)
    cv2.imwrite(os.path.join(out, 'map.png'), np.clip(np.rint((m - lo) / (hi - lo) * 255), 0, 255).astype(np.uint8))
    for name, s in S['stops'].items():
        p, _ = compose(s['frames'], cache); cv2.imwrite(os.path.join(out, name + '.png'), p.clip(0, 255).astype(np.uint8))
        e, n = np.radians(s['lon']) * RM * COS, np.radians(s['lat']) * RM
        gt[name] = [round((e - (cx - SIZE / 2)) / RES, 2), round(((cy + SIZE / 2) - n) / RES, 2)]
    json.dump({'stops': gt, 'tolerance_px': 40}, open(os.path.join(out, 'gt.json'), 'w'), indent=2)

if __name__ == '__main__':
    main(*sys.argv[1:3])
