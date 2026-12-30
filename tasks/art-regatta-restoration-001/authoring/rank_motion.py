"""Post hoc endpoint ranks. No preset stroke candidates used during tracking."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'solution'))
from inspect_film import WINDOWS,sample,cv2,np
from itertools import product
def check(path):
    offsets=(6,7,8)
    schedule=[8+i*74 for i in range(6)]
    where={s+e+d*k for s in schedule for e,d in [(0,1),(66,-1)] for k in (0,*offsets)}
    frames={k:cv2.cvtColor(a,cv2.COLOR_BGR2GRAY) for k,a in sample(path,where).items()}
    dx=np.zeros((5,6,2,3))
    for h,(x,y,w,z) in enumerate(WINDOWS):
        for j,s in enumerate(schedule):

            for b,(e,d) in enumerate([(0,1),(66,-1)]):
                ref=frames[s+e]
                temp=ref[y-z//2:y+z//2,x-w//2:x+w//2]
                for m,k in enumerate(offsets):
                    test=frames[s+e+d*k]
                    loc=cv2.matchTemplate(test[y-z//2-39:y+z//2+39],temp,cv2.TM_CCOEFF_NORMED)
                    _,_,_,(peak,_)=cv2.minMaxLoc(loc)
                    dx[h,j,b,m]=peak+w//2-x
    for k,off in enumerate(offsets):
        # For the same wheel the rod terms cancel between these two ends.
        a,b=dx[:,:,0,k],dx[:,:,1,k]
        diff=a-b
        sign=np.sign(np.median(diff,axis=1,keepdims=True))
        order=np.argsort(np.argsort(np.abs(diff),axis=1),axis=1)
        length=sign*(3+order//2)
        end=np.sign((a+b)*sign)
        gaps=np.diff(np.sort(abs(diff),axis=1),axis=1)[:,[1,3]]
        print('offset',off,'signed throw by rank',length.astype(int).tolist())
        print('piston bias',end.astype(int).tolist(),'raw paired shifts',diff.astype(int).tolist())
        print('minimum rank boundary gap',int(gaps.min()),'pixels, smallest absolute bias',int(abs(a+b).min()))

if __name__=='__main__':
    check(sys.argv[1])
