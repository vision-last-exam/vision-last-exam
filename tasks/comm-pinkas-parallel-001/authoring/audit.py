"""Rank the historical parallel under simple image and layout models.
Run with the path of an extracted environment/assets directory.
"""
import csv
from pathlib import Path
import sys

import numpy as np
from PIL import Image


def rank(baseline,name,ids,features):
    x=np.array(features,dtype=float)
    x-=x.mean(0)
    x/=np.maximum(np.linalg.norm(x,axis=1,keepdims=True),1e-8)
    distance=x@x.T
    i,j=np.triu_indices(len(x),1)
    s=distance[i,j]
    allowed=np.array([ids[a][0]!=ids[b][0] for a,b in zip(i,j)])
    s=s[allowed]
    best=np.argmax(s)
    score=distance[ids.index(baseline[0]),ids.index(baseline[1])]
    print(name,"top",ids[i[allowed][best]],ids[j[allowed][best]],"strictly better pairs",int((s>score).sum()),"/",len(s))


if __name__=="__main__":
    root=Path(sys.argv[1])
    table=list(csv.reader((root/"lines.csv").open()))[1:]
    ids=[]
    direct=[]
    shape=[]
    layout=[]
    prev=None
    for row in table:
        page,i,l,t,r,b=map(int,row)
        if page!=prev:
            img=Image.open(root/f"page_{page:02}.webp").convert("L")
            prev=page
        crop=img.crop((l,t,r,b))
        ids.append((page,i))
        raw=np.asarray(crop.resize((160,24)),float)
        direct.append(raw.ravel())
        shape.append((255-raw).sum(0))
        layout.append((l/img.width,t/img.height,r/img.width,b/img.height))
    for name,f in (("coordinates",layout),("texture",direct),("ink profile",shape)):
        rank([(16,29),(20,27)],name,ids,f)
