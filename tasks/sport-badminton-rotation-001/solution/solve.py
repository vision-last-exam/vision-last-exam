import cv2,json,sys,math,numpy as np
from pathlib import Path

def main(w):
    cap=cv2.VideoCapture(str(Path(w)/'input.mp4')); frames=[]
    while True:
        ok,im=cap.read()
        if not ok: break
        frames.append(im)
    out={'passes':{}}
    for bi in range(4,16):
        fs=frames[bi*32:(bi+1)*32]; centers=[]; angles=[]; center_valid=[]
        for im in fs:
            blue=cv2.inRange(im,np.array([150,0,0],np.uint8),np.array([255,130,130],np.uint8))
            my,mx=np.where(blue>0)
            cyan=cv2.inRange(im,np.array([0,120,120],np.uint8),np.array([150,255,255],np.uint8))
            cyy,cxx=np.where(cyan>0)
            if len(cxx): cx,cy=float(cxx.mean()),float(cyy.mean()); center_valid.append(True)
            elif centers: cx,cy=centers[-1]; center_valid.append(False)
            else: cx,cy=0.,0.; center_valid.append(False)
            centers.append((cx,cy))
            angles.append(math.atan2(float(my.mean())-cy,float(mx.mean())-cx) if len(mx) else np.nan)
        q=np.arange(32); xy=np.asarray(centers); good=np.asarray(center_valid,dtype=bool); seg=[]
        for lo,hi in ((0,12),(18,32)):
            ok=good[lo:hi]
            if ok.sum()>3: seg.append(np.polyfit(q[lo:hi][ok],xy[lo:hi,1][ok],1))
        line=np.mean(seg,axis=0) if seg else np.polyfit(q[good],xy[good,1],1)
        yi=np.polyval(line,q)
        f=int(np.argmin(abs(yi-60))); vy=line[0]; vx=np.polyfit(q[good],xy[good,0],1)[0]
        rates=[]; a=np.asarray(angles)
        for lo,hi in ((0,12),(18,32)):
            ok=~np.isnan(a[lo:hi]); tt=q[lo:hi][ok]
            if ok.sum()>4: rates.append(abs(np.polyfit(tt,np.unwrap(a[lo:hi][ok]),1)[0])*30/(2*math.pi))
        rate=float(np.median(rates)) if rates else 0.0
        out['passes'][f'{bi-3:02d}']={'direction':'down' if vy>0 else 'up','frame':f,'spin_rps':round(rate,2),'speed_px_s':round(float(abs(vx)*30),1)}
    Path(w,'answer.json').write_text(json.dumps(out))
if __name__=='__main__': main(sys.argv[1])
