"""Create two public-media contact sheets. After reading, pair crops by label."""
from pathlib import Path
import sys
import numpy as np
from PIL import Image
from balance import census,glyphs
def sheets(p,out,cols):
    out.mkdir(parents=True,exist_ok=True)
    for side,a in enumerate(census(p,cols=cols)[:2]):
        for start in range(0,36,12):
            g=a[start*cols:(start+12)*cols]
            n=g.shape[-1]
            plane=(255-g.reshape(12,cols,n,n).transpose(0,2,1,3).reshape(12*n,cols*n)*255)
            for i in range(1,cols):plane[:,i*n]=185
            for i in range(1,12):plane[i*n,:]=185
            Image.fromarray(plane.astype('uint8')).save(out/f'read{side}_{start}.png')
def build(p,readings,dest,cols):
    roster=(p/'repertoire.txt').read_text().split()
    a,b=readings.read_text().strip().split('\n\n')
    pages=[]
    for k,(txt,arr) in enumerate(zip((a,b),census(p,cols=cols)[:2])):
        labels=''.join(txt.split())
        dic={c:i for i,c in enumerate(labels)}
        assert sorted(labels)==sorted(r[k] for r in roster)
        pages.append(glyphs(arr)[[dic[r[k]] for r in roster]])
    combined=np.concatenate(pages,axis=2)
    img=combined.reshape(-1,24,28,56).transpose(0,2,1,3).reshape(-1,24*56)
    Image.fromarray(img).save(dest)
if __name__=='__main__':
    p=Path(sys.argv[1]);d=Path(sys.argv[2]);cols=int(sys.argv[3])
    sheets(p,d,cols)
    if len(sys.argv)>4:build(p,Path(sys.argv[4]),d/'letters.png',cols)
