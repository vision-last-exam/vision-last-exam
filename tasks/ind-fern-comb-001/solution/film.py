"""Register the open lid and read the signed yoke stroke."""
import numpy as np
import cv2
from read import picture

def survey(root):
    cv2.setNumThreads(1)
    capture=cv2.VideoCapture(str(root/'mill.mp4'),cv2.CAP_FFMPEG,
                             [cv2.CAP_PROP_N_THREADS,1])
    def image(no):
        capture.set(cv2.CAP_PROP_POS_FRAMES,no)
        ok,frame=capture.read()
        assert ok
        return cv2.cvtColor(frame,cv2.COLOR_BGR2GRAY)
    jaw=image(80)
    original=picture(root,'face').astype('uint8')
    exemplar=cv2.cvtColor(original,cv2.COLOR_RGB2GRAY)
    # In the open-lid inspection the 43-pitch length spans about 680 px.
    # Compare both proper rotations. The hinge runs along one short edge.
    score=[]
    for rotation in (1,-1):
        scaled=cv2.resize(np.rot90(exemplar,rotation),(520,723),interpolation=cv2.INTER_AREA)
        small=scaled[69:-69,48:-48]
        score.append(cv2.matchTemplate(jaw,small,cv2.TM_CCOEFF_NORMED).max())
    print('open vs inspection CCW/CW',score)
    # Track the broad yoke cap across the two dead centres. Scale measured
    # on the brass graduation immediately behind it, 110 px per five divisions.
    right=image(225)
    left=image(235)
    # Ring of the crank pin includes a dark annulus, light hub and brass rim.
    def locate(view):
        # find centres of near-circular metal bosses along the horizontal diameter
        yy,xx=np.mgrid[-28:29,-28:29]
        radius=np.hypot(xx,yy)
        radial=np.select([radius<7,radius<15,radius<20,radius<25],
                         [220,61,204,25],105).astype('uint8')
        sim=cv2.matchTemplate(view[316:478,415:865],radial,cv2.TM_CCOEFF_NORMED)
        _,peak,_,(x,y)=cv2.minMaxLoc(sim)
        return x+415+28,peak
    r,a=locate(right)
    l,b=locate(left)
    capture.release()
    print('end centres',r,l,'similarity',a,b)
    return np.argmax(score)==0, round(abs(l-r)/44),int(np.sign(l-r))
