"""Check repeated-form cue and available vertical space. No GT or other images."""
from joint import *
def strokes(im):
    g=cv.GaussianBlur(im.astype('float32'),(0,0),1.25)
    return np.maximum(0,g-cv.GaussianBlur(g,(0,0),6))
def run_reading():
    X=strokes(read("X"))
    F=np.rot90(read("F")).copy()
    f=strokes(F);scores=[]
    for size in (36,44,52):
        i=size//2
        tpl=X[143-i:143+i,100-i:100+i]
        for radius in [6,12,18]:
            r=dict(width=size,search=radius)
            for key,x in [('left',100),('right',282)]:
                fits=[]
                for s in range(7,14):
                    a=cv.resize(tpl,None,fx=s/10,fy=s/10)
                    h=a.shape[0]//2
                    M=cv.matchTemplate(f,a,cv.TM_CCORR_NORMED)
                    u=x-radius-h
                    v=99-radius-h
                    _,p,_,(dx,dy)=cv.minMaxLoc(M[v:v+2*radius+1,u:u+2*radius+1])
                    fits.append([round(p,4),dx+x-radius,dy+99-radius,s/10])
                r[key]=max(fits)
            scores.append(r)
    limits=[]
    for t in [100,120,140,160,180]:
        b=len(f)-1-body(F,t)[::-1].argmax(axis=0)
        limits.append(dict(threshold=t,axis=int(b[282]),maximum=int(b[265:301].max())))
    return dict(scores=scores,edges=limits)
if __name__=='__main__': print(json.dumps(run_reading(),indent=1))
