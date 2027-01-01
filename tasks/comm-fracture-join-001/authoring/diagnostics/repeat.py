"""Retrospective visual cue check on X and the eight candidates only.
A repeated sign is a comparison point, not a target placement."""
from image_only import names,body,images,rotations,strokes,cv,np,json
targets=[p for n in names for p in rotations(n,body(images[n]))]
x=strokes(images["X"])
results=[]
for size in (36,44,52):
    templ=x[143-size//2:143+size//2,100-size//2:100+size//2]
    poses=[]
    for pose,im,mask,start,width,top in targets:
        peaks=[]
        for i in range(5,16):
            patch=cv.resize(templ,None,fx=i/10,fy=i/10)
            h=patch.shape[0]//2
            sim=cv.matchTemplate(im,patch,cv.TM_CCORR_NORMED)
            _,s,_,(u,v)=cv.minMaxLoc(sim)
            peaks.append(dict(score=round(float(s),6),pose=pose,x=u+h,y=v+h,scale=i/10))
        poses.append(max(peaks,key=lambda z:z['score']))
    results.append(dict(size=size,ranking=sorted(poses,key=lambda z:-z['score'])))
print(json.dumps(results,indent=1))
