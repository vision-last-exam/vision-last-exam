import cv2, numpy as np,solve
def caption(text,w,h):
    canvas=np.full((h,w),255,np.uint8)
    cv2.putText(canvas,text,(3,h//2+6),0,0.6,0,1,cv2.LINE_AA)
    return canvas
sheets=[]
for i,(t,d) in enumerate(zip(solve.trumps,solve.dealers),1):
    img=cv2.imread('R%02d.png'%i,0)
    img=cv2.resize(img[:,300:1650],(540,50),interpolation=cv2.INTER_AREA)
    sheets.append(np.hstack([caption(f'{i:02} {t} {d}',85,50),img]))
cv2.imwrite('headers_audit.png',np.vstack(sheets))
X,labels=solve.extract_all()
cv2.imwrite('templates.png',np.vstack([np.hstack([np.vstack([255-X[solve.opener.index(s+r)],caption(s+r,72,28)]) for r in solve.ranks]) for s in 'CDHS']))
