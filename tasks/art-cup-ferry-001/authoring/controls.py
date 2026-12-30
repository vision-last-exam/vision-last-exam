"""Supplementary raw cue tests. Run after evidence.py caches exist."""
import sys
from pathlib import Path
import pickle, json
import numpy as np
import cv2
src=Path(__file__).resolve().parents[1]/'solution'
sys.path.insert(0,str(src))
from recover import invert,camera,project,plumb,design,calibration,response,moments,STOPS
cv2.setNumThreads(1)

def cues(name):
    frames=json.loads(Path(name+'.json').read_text())
    answer=np.array(frames['stops'][11])[frames['loads']]
    truth=np.array([f['moment'] for f in frames['frames']])[STOPS[:,0]]
    Q,L=pickle.loads(Path(name+'.pkl').read_bytes())
    S,obs,(a,b,d)=invert(Q,L)
    R=camera(a,b)
    # Stabilize to the lid plane from the same unprivileged optical fits.
    cap=cv2.VideoCapture(name+'.mp4',cv2.CAP_FFMPEG,[cv2.CAP_PROP_N_THREADS,1])
    previous=None
    trace=[]
    patches=[]
    area=[]
    quad=np.array([[-3,-3],[3,-3],[-3,3],[3,3]])
    for i,s in enumerate(S):
        ok,img=cap.read()
        assert ok
        if i<72:continue
        pts=project(quad,R@plumb(s),d,.216)
        H=cv2.getPerspectiveTransform(pts.astype('f'),((quad+3)*60).astype('f'))
        gray=cv2.cvtColor(img,cv2.COLOR_BGR2GRAY)
        plane=cv2.warpPerspective(gray,H,(360,360))
        if previous is not None:
            trace.append(cv2.absdiff(gray,last).mean())
            diff=cv2.absdiff(plane,previous)
            patches.append(diff.reshape(6,60,6,60).mean(axis=(1,3)).ravel())
        area.append((plane>210).reshape(6,60,6,60).mean(axis=(1,3)).ravel())
        previous=plane
        last=gray
    cap.release()
    hz=np.fft.rfftfreq(len(trace),1/16)
    spec=abs(np.fft.rfft(np.array(trace)-np.mean(trace)))
    print(name,'strongest frame difference frequencies Hz',hz[np.argsort(-spec)[:3]])
    for desc,energy in [('frame difference',np.mean(patches,axis=0)),('lid visibility',np.mean(area,axis=0)),
                        ('central frame difference',np.mean(patches[160:240],axis=0))]:
        guess=np.argsort(-energy)[:8]
        print(desc,'predicted',guess+1,'hits',np.isin(answer,guess).sum())
    # Retain optics and the actual forward family but remove the calibration pulses.
    # Nominal equal stiffness and damping from the initialization only.
    nominal=np.array([75.,0.,25.,25.])
    op=design(nominal)
    decay=response(nominal)[0]
    t=S[63].copy()
    y=[]
    for s in S[64:]:
        t=decay@t
        y.extend(s-t)
    m=(np.linalg.pinv(op)@y)[:50].reshape(-1,2)
    print('uncalibrated isotropic model, correct rest pairs',np.sum(np.all(np.rint(m)==truth,axis=1)),
          'worst error',abs(m-truth).max(),'central',m[12])
    # One measured calibration transferred without fitting the other two.
    Q0,L0=pickle.loads(Path('trial.pkl').read_bytes())
    p0=moments(invert(Q0,L0)[0])[2]
    p=design(p0)
    decay=response(p0)[0]
    t=calibration(p0)[-1]
    y=[]
    for s in S[64:]:
        t=decay@t
        y.extend(s-t)
    m=(np.linalg.pinv(p)@y)[:50].reshape(-1,2)
    print('transferred mechanical model, correct rest pairs',np.sum(np.all(np.rint(m)==truth,axis=1)),
          'worst error',abs(m-truth).max())
    print('text-only 1..8 hits',np.sum(answer<8))
for case in sys.argv[1:]:
    cues(case)
