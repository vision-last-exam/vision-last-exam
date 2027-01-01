"""Post hoc stress test: give the method C as a comparison source.
C stays upright. No answer access until every patch has made its prediction."""
from image_only import images, body, rotations, names, strokes, cv, np, json, task
import runpy
from collections import Counter
image=images["C"]
ink=strokes(image)
m=body(image)
targets=[p for n in names if n!="C" for p in rotations(n,body(images[n]))]
def pred(x,y,w):
    query=ink[y-w//2:y+w//2,x-w//2:x+w//2]
    best=(-1,"")
    for scale in (.5,.7,.9,1.1,1.3,1.5):
        patch=cv.resize(query,None,fx=scale,fy=scale)
        for pose,im,mask,start,width,_ in targets:
            sim=cv.matchTemplate(im,patch,cv.TM_CCORR_NORMED)
            h=patch.shape[0]//2
            sim[mask[h:h+sim.shape[0],h:h+sim.shape[1]]==0]=-1
            _,s,_,(a,b)=cv.minMaxLoc(sim)
            if s>best[0]:
                j=min(2,int((a+h-start)*3/(width-1)))
                best=(s,pose+"LMR"[j])
    return dict(x=x,y=y,w=w,key=best[1],score=round(best[0],6))
rows=[]
for w in (48,72):
    for y in range(w//2,image.shape[0]-w//2+1,w):
        for x in range(w//2,image.shape[1]-w//2+1,w):
            if m[y-w//2:y+w//2,x-w//2:x+w//2].mean()>=.8:
                rows.append(pred(x,y,w))
ref=json.loads((task/'tests/gt.json').read_text())
grade=runpy.run_path(str(task/'tests/evaluate.py'))['grade']
for r in rows:
    k=r['key']
    r['reward']=grade(dict(mate=k[0],turn=int(k[1:-1]),third=k[-1]),ref)['reward']
print(json.dumps(rows,indent=1))
