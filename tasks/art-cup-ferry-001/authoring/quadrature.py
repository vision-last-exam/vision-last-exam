"""Numerically test quadrature error on the entire displacement basis."""
import sys
from pathlib import Path
import numpy as np
from scipy.linalg import expm
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'solution'))
from recover import design, BASE
K=np.array([[73.8,10.8],[10.8,73.8]])
C=np.diag([34.,14.])
A=-np.linalg.solve(C,K)/16
B=-np.linalg.inv(C)/16
D=expm(A)
def gauss(n):
    nodes,weights=np.polynomial.legendre.leggauss(n)
    kernels=[expm(A*(1-t)*.5)@B*w*.5 for t,w in zip(nodes,weights)]
    H=np.array(kernels)
    I=np.zeros((2,98))
    rows=[]
    for t in range(64,472):
        I=D@I
        k=0
        while k<len(BASE) and BASE[k]<t:k+=1
        j=t-BASE[k-1]
        if k==0 or j>12:
            I[:,2*k:2*k+2]+=H.sum(axis=0)
        else:
            u=(j-1+(nodes+1)*.5)/12
            angle=np.pi*u*u*(1.5-u)
            for col,w in [(k-1,1-np.sin(angle)),(k,np.sin(angle)),(k+24,np.cos(angle)+np.sin(angle)-1)]:
                I[:,2*col:2*col+2]+=np.tensordot(w,H,axes=1)
        rows.append(I)
    return np.vstack(rows)
exact=gauss(24)
nom=design([73.8,10.8,34.,14.])
bound=np.r_[[18]*50,[4]*48]
print('10 vs 24 node slope bound',np.max(abs(gauss(10)-exact)@bound))
print('80 midpoint vs 24 node slope bound',np.max(abs(nom-exact)@bound))
print('using up to 400 gain, moment allowance',400*np.max(abs(nom-exact)@bound))
import pickle
from recover import invert,moments
for case in sys.argv[1:]:
    S=invert(*pickle.loads(Path(case+'.pkl').read_bytes()))[0]
    W=moments(S)[3][:50]
    print(case,'full signed operator max',np.max(abs(W@(nom-exact))@bound))
