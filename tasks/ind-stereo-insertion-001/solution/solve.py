import cv2,json,sys,numpy as np
from pathlib import Path

def main(w):
    cap=cv2.VideoCapture(str(Path(w)/'input.mp4')); ims=[]
    while True:
        ok,im=cap.read()
        if not ok: break
        ims.append(im)
    out={'trials':{}}
    holes=np.array([45.,80.,115.])
    for bi in range(8):
        left=[]; right=[]; ys=[]
        for im in ims[bi*40:(bi+1)*40]:
            m=cv2.inRange(im,np.array([180,100,0],np.uint8),np.array([255,230,120],np.uint8))
            n,lab,st,cen=cv2.connectedComponentsWithStats(m)
            pts=[(float(cx),float(cy),int(s[4])) for (cx,cy),s in zip(cen[1:],st[1:]) if s[4]>=15]
            ls=[p for p in pts if p[0]<160]; rs=[p for p in pts if p[0]>=160]
            l=max(ls,key=lambda p:p[2]) if ls else (np.nan,np.nan,0); r=max(rs,key=lambda p:p[2]) if rs else (np.nan,np.nan,0)
            left.append(l[0]); right.append(r[0]-160 if rs else np.nan); ys.append(l[1])
        x=np.asarray(left); xr=np.asarray(right); y=np.asarray(ys); disp=x-xr
        base=np.nanmedian(disp[:10]); changes=np.where(disp>base+1.0)[0]; contact=int(changes[0]) if len(changes) else 18
        finite=disp[np.isfinite(disp)]; tt=np.arange(40); ok=np.isfinite(disp)&(tt>=20); z=3600.0/disp[ok]; depth=-8.0*float(np.polyfit(tt[ok],z,1)[0])
        mid=float(np.nanmedian(x[24:32]-base/2)); hole=int(np.argmin(abs(holes-mid)))+1
        hand='cw' if np.polyfit(np.arange(12),y[:12],1)[0]>0 else 'ccw'
        out['trials'][f'{bi+1:02d}']={'hole':hole,'hand':hand,'contact_frame':contact,'depth_mm':round(depth,1)}
    Path(w,'answer.json').write_text(json.dumps(out))
if __name__=='__main__': main(sys.argv[1])
