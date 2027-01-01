"""Conditional comparison of two readings, after identifying F and orientation."""
from image_only import images,body,cv,np,strokes,json
X=images["X"]
F=np.rot90(images["F"]).copy()
results=[]
for size in (36,44,52):
    x=strokes(X)
    templ=x[143-size//2:143+size//2,100-size//2:100+size//2]
    y=strokes(F)
    for span in (6,12,18):
        rec={}
        for side,u in (("left",100),("right",282)):
            peaks=[]
            for scale in (.7,.8,.9,1.,1.1,1.2,1.3):
                patch=cv.resize(templ,None,fx=scale,fy=scale)
                h=patch.shape[0]//2
                s=cv.matchTemplate(y,patch,cv.TM_CCORR_NORMED)
                # Same window height in both columns.
                peaks.append(float(s[99-span-h:99+span+1-h,u-span-h:u+span+1-h].max()))
            rec[side]=round(max(peaks),4)
        results.append(dict(size=size,span=span,**rec))
edge=[]
for threshold in (100,120,140,160,180):
    x,f=[body(k,threshold) for k in (X,F)]
    lx,_,wx,_=cv.boundingRect(x)
    lf,_,wf,_=cv.boundingRect(f)
    cx=lx+(wx-1)/2
    bottom=x.shape[0]-1-x[::-1].argmax(axis=0)
    top=f.argmax(axis=0)
    for side,u in (('left',103),('right',283)):
        for dx in range(u-100-10,u-100+11):
            points=np.arange(lx,lx+wx)
            real=points[(points+dx>=lf)&(points+dx<lf+wf)]
            diff=bottom[real].astype(float)-top[real+dx]
            edge.append(dict(side=side,t=threshold,dx=dx,fraction=round(float((cx+dx-lf)/(wf-1)),5),
                             overlap=round(len(real)/wx,4),rms=round(float(diff.std()),4)))
print(json.dumps(dict(sign=results,edge=edge),indent=1))
