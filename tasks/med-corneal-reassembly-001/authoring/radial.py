"""Post hoc optical consistency check for E and K panels, no code from solvers."""
import json
from pathlib import Path
import cv2
import numpy as np
from scipy.optimize import linear_sum_assignment

root = Path(__file__).resolve().parents[1]
path = root / 'environment/assets'
def panel(stem):
    return cv2.imread(str(path / (stem + '.png')))[::4, :388:4]
def values(stem):
    hue = cv2.cvtColor(panel(stem), cv2.COLOR_BGR2HSV)[:,:,0].astype(float)
    hue[hue > 150] -= 180
    return -hue
y, x = np.mgrid[-48:49, -48:49] / 37
r = np.hypot(x,y)
valid = np.ptp(panel('E1'),axis=2) > 0
e = np.stack([values('E'+str(i)) for i in range(1,9)],-1)
k = np.stack([values('K'+str(i)) for i in range(1,9)],-1)
def norm(z):
    return z / np.linalg.norm(z,axis=0)
def fit(order, radius):
    use = valid & (r <= radius)
    u,v = x[use],y[use]
    degree = [(i,d-i) for d in range(order+1) for i in range(d+1)]
    design = np.array([u**a*v**b for a,b in degree]).T
    coeff = np.linalg.lstsq(design,e[use],rcond=None)[0]
    # The radial derivative multiplied by radius scales each monomial by its degree.
    deriv = -design @ (coeff * np.array([a+b for a,b in degree])[:,None])
    r2 = u*u+v*v
    observed = k[use]*r2[:,None]
    # Unknown reference sphere, instrument tilt and color origin.
    nuisance = np.stack([u,v,r2],axis=1)
    def residual(z):
        return norm(z - nuisance @ np.linalg.lstsq(nuisance,z,rcond=None)[0])
    scores = residual(deriv).T @ residual(observed)
    _,idx = linear_sum_assignment(-scores)
    delta = scores[2,4]+scores[4,0]-scores[2,0]-scores[4,4]
    return idx+1,delta
if __name__=='__main__':
    gt = json.loads((root/'tests/gt.json').read_text())
    target = [int(gt['E'+str(i)][0][1:]) for i in range(1,9)]
    for order in [3,4,5,6]:
        for radius in [.7,.85,1.0]:
            pred,delta = fit(order,radius)
            print(order,radius,pred.tolist(),int((pred==target).sum()),'true minus E3/E5 swap',round(delta,4))
