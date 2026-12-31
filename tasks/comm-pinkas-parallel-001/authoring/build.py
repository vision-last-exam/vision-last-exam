"""Generate a complete, line-indexed copy of the published register.
python build.py path/to/directory_with_zip new_destination
"""
import csv
import hashlib
import io
import json
from pathlib import Path
import sys
from xml.etree import ElementTree as ET
import zipfile

import numpy as np
from PIL import Image
from scipy.ndimage import uniform_filter


def plain(s):
    return "".join(c for c in s if "א"<=c<="ת")


def catalog(z):
    names=sorted((n for n in z.namelist() if n.endswith(".xml")),
                 key=lambda f:hashlib.sha256(("page|"+Path(f).name).encode()).hexdigest())
    for idx,path in enumerate(names,1):
        page=ET.fromstring(z.read(path)).find("{*}Page")
        entries=[]
        for j,line in enumerate(page.findall(".//{*}TextLine"),1):
            text=plain(line.findtext("{*}TextEquiv/{*}Unicode") or "")
            if not text:
                continue
            pts=np.array([tuple(map(int,p.split(","))) for p in line.find("{*}Coords").attrib["points"].split()])
            rect=np.r_[pts.min(0),pts.max(0)+1]
            entries.append((j,text,rect))
        yield idx,path,entries


def compare(log,n):
    group={}
    for page,idx,letters in log:
        for i in range(len(letters)-n+1):
            token=letters[i:i+n]
            group.setdefault(token,set()).add((page,idx))
    return {k:v for k,v in group.items() if len({p for p,_ in v})>1}


def main(root,out):
    z=zipfile.ZipFile(root/"pinkas_dataset.zip")
    assets=out/"assets"
    assets.mkdir(parents=True,exist_ok=False)
    records=[]
    cross={}
    positions=[]
    page=0
    skipped=[]
    for _,path,lines in catalog(z):
        source=path[:-3]+"jpg"
        im=Image.open(io.BytesIO(z.read(source))).convert("L")
        if not lines:
            skipped.append(Path(path).name)
            continue
        page+=1
        cross[page]=Path(path).name
        rows=np.stack([x[2] for x in lines])
        lo=np.maximum(0,rows[:,:2].min(0)-35)
        hi=np.minimum(im.size,rows[:,2:].max(0)+35)
        size=np.rint((hi-lo)*(2/3)).astype(int)
        sc=size/(hi-lo)
        raw=np.asarray(im.crop((*lo,*hi)).resize(tuple(size),Image.Resampling.LANCZOS),float)
        bg=uniform_filter(raw,47)
        # Suppress nonuniform illumination while retaining continuous stroke tones.
        a=Image.fromarray(np.rint(np.clip(268+1.85*(raw-bg),0,255)).astype("uint8"))
        a.save(assets/f"page_{page:02}.webp",quality=76,method=5)
        for j,text,r in lines:
            box=np.rint((r-np.tile(lo,2))*np.tile(sc,2)).astype(int)
            records.append((page,j,text))
            positions.append([page,j,*box])
    cross["empty"]=skipped
    with (assets/"lines.csv").open("w") as f:
        w=csv.writer(f)
        w.writerow(["page","line","x0","y0","x1","y1"])
        w.writerows(positions)
    print(len(records),len(cross),sum(f.stat().st_size for f in assets.iterdir()))
    for n in range(max(len(r[2]) for r in records),0,-1):
        hits=compare(records,n)
        if hits:
            break
    assert len(hits)==1
    a,=hits.values()
    assert len(a)==2
    result={"lines":sorted(a)}
    print(n,result)
    (out/"gt.json").write_text(json.dumps(result)+"\n")
    (out/"source_rows.json").write_text(json.dumps(cross,indent=1)+"\n")


if __name__=="__main__":
    main(Path(sys.argv[1]),Path(sys.argv[2]))
