import cv2,json,sys,numpy as np
from pathlib import Path

def main(w):
    cap=cv2.VideoCapture(str(Path(w)/'input.mp4')); ims=[]
    while True:
        ok,im=cap.read()
        if not ok: break
        ims.append(im)
    out={'attempts':{}}
    for bi in range(12):
        xs=[]
        for im in ims[bi*32:(bi+1)*32]:
            m=cv2.inRange(im,np.array([180,180,0],np.uint8),np.array([255,255,120],np.uint8)); y,x=np.where(m>0)
            xs.append(float(x.mean()) if len(x) else np.nan)
        x=np.asarray(xs); t=np.arange(32); good=~np.isnan(x); base=np.polyfit(t[:10],x[:10],1); residual=x-np.polyval(base,t)
        candidates=np.where(np.abs(residual)>=1.5)[0]; contact=int(candidates[0]) if len(candidates) else int(np.argmax(abs(np.diff(x,2)))+1)
        tail=residual[min(contact+2,31):]
        if len(tail) and float(np.mean(tail[-8:]))>2.5:
            mode='slip'
        elif len(tail) and float(np.max(tail)-np.min(tail))>5.0:
            mode='compliant'
        else:
            mode='rigid'
        if mode=='rigid':
            contact=int(np.argmax(np.abs(residual[10:18]))+10)
        impulse={'rigid':40,'slip':100,'compliant':160}[mode]
        out['attempts'][f'{bi+1:02d}']={'mode':mode,'contact_frame':contact,'impulse':impulse}
    Path(w,'answer.json').write_text(json.dumps(out))
if __name__=='__main__': main(sys.argv[1])
