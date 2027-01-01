"""Test the local order of old channels and measure transverse relief independently."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.signal import find_peaks

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root/'solution'))
from solve import section

z = np.asarray(Image.open(root/'environment/assets/dem.png'))*.004


def reach(s, h):
    x,r = section(z,h)
    k = s-x[0]
    print('s, h, relief at +/-6 m',s,h,(r[k-6]-r[k],r[k+6]-r[k]))
    pts = [(h,s)]
    for direction, length in [(-1,12 if h==0 else 6),(1,4 if h==0 else 10)]:
        prev = s
        for i in range(1,length+1):
            level = h+i*direction
            a,b = section(z,level)
            troughs = a[find_peaks(-b, prominence=.05)[0]]
            new = troughs[np.argmin(abs(troughs-prev))]
            assert abs(new-prev)<=3
            pts.append((level,new))
            prev = new
    x,y = np.array(pts).T
    return np.polyfit(x-16, y, 1)[1]


for upper,lower in [(-145,-60),(0,71),(59,138)]:
    print('projected separation (m)',reach(lower,32)-reach(upper,0))
