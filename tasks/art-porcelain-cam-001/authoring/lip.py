"""Second analysis via ceramic silhouette. Does not use the relief marks."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'solution'))
from read import scan, channel_samples, align
from scipy.optimize import least_squares
import numpy as np

def fit(img):
    # Read the outside bottom facet (after inversion, also outside top).
    # Raw clay has more red than blue, all background pixels are dark.
    red=img[:,:,2]
    xx=np.arange(70,226)
    yy=319.5-np.argmax(red[::-1,xx]>72,axis=0)
    R=24/(2*np.pi)
    def residual(p):
        a,b=np.deg2rad(p)
        # x screen = -R sin(theta + yaw) + (R-.12) sin(yaw)
        angle=np.arcsin(((R-.12)*np.sin(a)-(xx-159.5)/256)/R)
        zz=-R*np.cos(angle)+(R-.12)*np.cos(a)
        return (159.5+256*(.5*np.cos(b)-zz*np.sin(b)))-yy
    result=least_squares(residual,[34.,30.],loss='soft_l1',bounds=([15,15],[50,48]))
    return result.x,np.mean(abs(result.fun))

def test(film):
    _,views=scan(film)
    angles=align(views)
    baseline=(channel_samples(views,angles,1)+channel_samples(views,angles,-1))*.5
    fit1,mae1=zip(*(fit(img) for img in views[27]))
    fit2,mae2=zip(*(fit(img[::-1,::-1]) for img in views[33]))
    p,q=np.array(fit1),np.array(fit2)
    est=(p+q)/2
    print('Max mean absolute contour error',max(mae1),max(mae2))
    print('Opposite fit difference',abs(p-q).max(axis=0))
    print('Shift from medallions',abs(est-np.column_stack(angles)).max(axis=0))
    def readings(a,b):
        group=(a[:,None],b[:,None])
        return (channel_samples(views,group,1)+channel_samples(views,group,-1))*.5
    for n in [0,.5,1,2]:
        grid=np.arange(-n,n+.01,.5)
        s=np.stack([readings(est[:,0]+u,est[:,1]+v) for u in grid for v in grid])
        change=np.any((s<130)!=(baseline<130),axis=0)
        print(n,len(s),change.sum(),round(s[:,baseline<130].max(),2),round(s[:,baseline>=130].min(),2))
if __name__=='__main__':
    test(sys.argv[1])
