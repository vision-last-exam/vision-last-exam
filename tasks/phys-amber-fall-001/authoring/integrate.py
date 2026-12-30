"""Additional whole-tier measurement. See the explicitly post hoc amendment."""
from pathlib import Path
import sys
import numpy as np
from PIL import Image
from film import cabinet,view


def capture(log,target):
    frames=[]
    for pulse in (0,16,58):
        all_ports=[]
        for i in range(36):
            housing=cabinet(int(log['hand'][0,i]),0)
            all_ports.append(view(log,0,i,pulse,housing)[:380])
        all_ports=np.stack(all_ports)
        if pulse!=16:
            assert np.max(np.ptp(all_ports[:,74:94,118:138,0],axis=0))==0
        frames.append(np.rint(all_ports.mean(axis=0)).astype(np.uint8))
    with Path(target).open('xb') as out:
        Image.fromarray(np.concatenate(frames,axis=1)).save(out,format='PNG')


if __name__=='__main__':
    capture(dict(np.load(sys.argv[1])),sys.argv[2])
