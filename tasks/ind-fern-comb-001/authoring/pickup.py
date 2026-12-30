"""Modal impulse response of the spring clickers and a common monitored rail."""
import sys, json
import numpy as np
from scipy.io import wavfile
from scipy.signal import fftconvolve
from pathlib import Path
from mechanism import FS, SEC

def kernels():
    # Damped bank driven through different bridle attachment points.
    f=np.array([381,612,907,971,1348,1592,1919,2469,2681,2992,3551,
                4021,4522,5116,6131,7048,8103])
    t=np.arange(round(FS*.18))/FS
    damp=51+f*.021
    modes=np.exp(-damp[:,None]*t)*np.cos(2*np.pi*f[:,None]*t)
    modes*=np.exp(-f[:,None]/5200)
    wav=[]
    for seat,width,s in zip([.18,.32,.61,.74],[4,7,3,6],[1,-.83,1.15,-1.0]):
        participation=np.sin(np.pi*seat*np.arange(1,len(f)+1))
        contact=np.sin(np.pi*(np.arange(width)+.5)/width)
        y=np.convolve(participation@modes,contact/contact.sum())[:len(t)]
        wav.append(s*y)
    return np.array(wav)

def vibrate(log):
    force=np.zeros((4,FS*SEC))
    # Slow references driven across a single bead, 200ms per pitch.
    for i in range(4):
        center=1+i//2
        force[i,round(FS*(center+(-1 if i%2==0 else 1)*.108))]=1
    for sample,fork,direction in log['contacts']:
        large=len(log['head'][fork][2])>=5
        force[2*int(large)+direction,sample]+=1
    return force

def write(log,path):
    force=vibrate(log)
    sig=sum(fftconvolve(q,h)[:SEC*FS] for q,h in zip(force,kernels()))
    gain=720
    print('peak',abs(sig).max()*gain,'max coincident',force.max())
    assert abs(sig).max()*gain<32766
    wavfile.write(path,FS,np.rint(sig*gain).astype('<i2'))
if __name__=='__main__':
    write(json.loads(Path(sys.argv[1]).read_text()),sys.argv[2])
