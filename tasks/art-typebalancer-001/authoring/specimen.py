"""Optional literacy plate, same repertoire as the text file, independent cut."""
from pathlib import Path
from render import ink
from PIL import Image
import numpy as np
import sys
def plate(p):
    pairs=(p/'repertoire.txt').read_text().split()
    cuts=[ink(c,'lx',80) for t in pairs for c in t]
    assert len({x.tobytes() for x in cuts})==len(cuts)
    raster=np.array(cuts).reshape(-1,12,2,80,80)
    raster=np.pad(raster,((0,0),(0,0),(0,0),(5,5),(5,5)))
    a=255-raster.transpose(0,3,1,2,4).reshape(-1,2160)
    a[::90]=212;a[:,::180]=152
    Image.fromarray(a).save(p/'specimen.png')
if __name__=='__main__':plate(Path(sys.argv[1]))
