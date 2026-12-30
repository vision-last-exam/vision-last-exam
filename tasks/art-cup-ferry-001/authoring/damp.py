"""Continuous overdamped support model integrated in modal coordinates."""
import numpy as np
from scipy.linalg import eigh

VISCOSITY=np.diag([34.,14.])

def integrate(frames,K):
    # C v' + K v = -M. Generalized modes are C-orthonormal.
    rates,Q=eigh(K,VISCOSITY)
    q=np.zeros(2)
    h=1/16
    x,w=np.polynomial.legendre.leggauss(10)
    x=(x+1)/2
    impulse=h*w[:,None]*.5*np.exp(-rates*h*(1-x[:,None]))
    for i,f in enumerate(frames):
        j=f['t']
        if 0<j<=12:
            # Evaluate every individual path between exposures.
            p0=np.array(frames[i-j]['coords'])
            p1=np.array(frames[i-j+12]['coords'])
            r=np.array(frames[i-j+6]['coords'])
            # Exact circular midpoint from fourfold geometry, rounded input.
            # Difference of the midpoint from the chord gives the common sagitta.
            a=np.round(2*((r-(p1+p0)*.5)/(np.sqrt(2)-1)-(p1-p0)*.5))/2
            b=p1-p0+a
            u=(j-1+x)/12
            t=(u*u*(3-2*u)*(np.pi/2))[:,None,None]
            pos=p0+a*(np.cos(t)-1)+b*np.sin(t)
            m=np.sum(pos[:,f['live']],axis=1)
        else:
            m=np.array(f['moment'])[None,:]
        q=q*np.exp(-rates*h)-((m@Q)*impulse).sum(axis=0)
        f['slope']=(Q@q).round(12).tolist()
        del f['live']
