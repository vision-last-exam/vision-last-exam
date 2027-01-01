"""Two camera crops and the force-opening path, at acquisition times only."""
import json
from pathlib import Path
import cv2 as cv
import numpy as np

H=Path(__file__).resolve().parent
P=H.parent
meas=json.loads((H/'measurement.json').read_text())
diag=json.loads((H/'diagnostic.json').read_text())
blind=json.loads((H/'visual.json').read_text())
paper=np.full((555,1110,3),(34,29,26),np.uint8)
ivory=(230,239,240)
gold=(58,189,251)
cyan=(231,205,79)
red=(145,145,255)

def word(x,y,s,col=ivory,r=.50):
    cv.putText(paper,s,(x,y),cv.FONT_HERSHEY_SIMPLEX,r,col,1,cv.LINE_AA)

def axis(x,y):
    return int(509+29*x),int(449-2.3*y)

def line(a,b,col=(70,62,58),w=1):
    cv.line(paper,a,b,col,w,cv.LINE_AA)

for left,i in ((20,11),(230,23)):
    image=cv.imread(str(P/'environment/assets'/f'view{i:02d}.png'))
    word(left,34,f'View {i:02d}',ivory,.58)
    paper[52:252,left:left+192]=cv.resize(image,(192,200),interpolation=cv.INTER_AREA)
    word(left,280,f"Fitted span  {diag['effective_length_px'][i]/13.25:.1f} mm",cyan,.46)
    word(left,307,f"Measured  {meas['load_path'][i-1][0]:.1f} N",gold,.46)
word(20,360,'More opening, less force',ivory,.70)
word(20,393,'As the crack advances, the free length grows.')
word(20,418,'A longer arm bends more under the same load.')
word(20,466,'The shaded area is machine work.',gold)
word(20,494,'22 intervals from the same opening stroke.',ivory,.47)
word(487,34,'Tensile force (N)',ivory,.60)
for y in range(0,151,30):
    line(axis(0,y),axis(19,y))
    word(466,axis(0,y)[1]+4,str(y),ivory,.46)
for x in range(0,19,3):
    line(axis(x,0),axis(x,155))
    word(axis(x,0)[0]-7,470,str(x),ivory,.47)
a=[axis(x,y) for y,x in meas['load_path']]
b=[axis(x,y) for x,y in zip(diag['fitted_opening_mm'][1:],diag['fitted_force_N'][1:])]
q=paper.copy()
cv.fillPoly(q,[np.asarray([a[0],*a, (a[-1][0],449),(a[0][0],449)],np.int32)],gold)
cv.addWeighted(paper,.83,q,.17,0,paper)
for points,c in ((a,gold),(b,cyan)):
    for k,l in zip(points,points[1:]):line(k,l,c,2)
    for u in points:cv.circle(paper,u,3,c,-1,cv.LINE_AA)
x=axis(0,blind['end_N'])[1]
cv.drawMarker(paper,(a[-1][0],x),red,cv.MARKER_TILTED_CROSS,12,2,cv.LINE_AA)
word(872,x+9,'Blind end force',red,.50)
word(753,492,'Pin opening (mm)',ivory,.53)
word(490,529,'Measured   1,684.3 mJ',gold,.55)
word(796,529,'Image fit   1,668.4 mJ',cyan,.55)
cv.imwrite(str(H/'evidence.png'),paper)
