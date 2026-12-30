"""Angularly indexed cams, one rehearsal cycle plus the replacement lift check."""
import sys,json,subprocess,random,math,pathlib,tempfile
import numpy as np
import cv2
from workshop import figure,stage,composite
cv2.setNumThreads(1)
directory=pathlib.Path(sys.argv[1])
db=json.loads((directory/'ledger.json').read_text())
rand=random.Random(int(sys.argv[2]))
film=directory/'rehearsal.mp4'
ff=['ffmpeg','-loglevel','error','-y','-threads','1','-filter_threads','1']
base=stage()
with tempfile.TemporaryDirectory(dir=directory) as tmp:
    td=pathlib.Path(tmp)
    segments=[]
    for n in range(32):
        first=(n%16)*64
        scene=np.tile(base,(8,8,1))
        parts=[]
        rebuilt=n>=16
        for a,b,v,*_ in db['new' if rebuilt else 'old'][first:first+64]:
            seed=rand.getrandbits(64)
            poses=[]
            for u in range(7):
                dy=round(16*(1+math.cos(math.pi*u/6)))
                sculpture=figure(a,b,v if rebuilt else None,random.Random(seed),1-dy/32)
                poses.append(composite(sculpture,base,dy))
            if rebuilt:
                cues=[0,0,0,1,2,3,4,5,6,6,6,6,6,6,6,6]
            else:
                cues=[6*v[k]+j*(v[k+1]-v[k]) for k in range(8) for j in range(6)]+[6*v[8]]
            parts.append([poses,cues])
        raw=td/'cut.rgb'
        with raw.open('wb') as f:
            for k in range(len(cues)):
                for j,(poses,indices) in enumerate(parts):
                    y,x=divmod(j,8)
                    scene[y*192:(y+1)*192,x*192:(x+1)*192]=poses[indices[k]]
                f.write(scene.data)
        seg='view%02d.mp4'%n
        subprocess.run(ff+['-f','rawvideo','-pix_fmt','rgb24','-s','1536x1536','-r','10','-i',str(raw),
                     '-map_metadata','-1','-an','-c:v','libx264','-preset','veryfast','-threads','1',
                     '-crf',str(sys.argv[3]),'-pix_fmt','yuv420p',str(td/seg)],check=True)
        segments.append('file '+seg)
        print(n,(td/seg).stat().st_size,flush=True)
    li=td/'index'
    li.write_text('\n'.join(segments)+'\n')
    subprocess.run(ff+['-f','concat','-i',str(li),'-map_metadata','-1','-an','-c','copy','-movflags','+faststart',str(film)],check=True)
print('Total',film.stat().st_size)
