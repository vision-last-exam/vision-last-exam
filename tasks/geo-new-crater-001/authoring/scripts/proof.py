# proof crops from the delivered PNGs only: before | after, 80x80 m around the reference
import cv2,json,numpy as np
g=json.load(open('ground_truth.json'));W='/private/tmp/claude-501/blindws/newcrater/images/';R=[]
for k,v in g.items():
    row=[]
    for q,c in (('before',v['before_xy']),('after',v['xy'])):
        im=cv2.imread(W+f'{k}_{q}.png',0);M=np.float32([[1/5,0,c[0]-40],[0,1/5,c[1]-40]])
        z=cv2.warpAffine(im,M,(400,400),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP);z=cv2.cvtColor(cv2.normalize(z,None,0,255,cv2.NORM_MINMAX),cv2.COLOR_GRAY2BGR)
        cv2.circle(z,(200,200),60,(0,200,255),2);cv2.putText(z,f'{k} {q}',(8,24),0,.7,(0,255,255),2);row.append(z)
    R.append(np.hstack(row+[np.zeros((400,8,3),np.uint8)]))
cv2.imwrite('proof.png',np.vstack([np.hstack(R[i:i+2]) for i in range(0,10,2)]))
