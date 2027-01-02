"""Reviewer view of two measured frames and the fitted return focus."""
import json
from pathlib import Path
import sys
import numpy as np
import cv2 as cv
from scipy import ndimage as ndi
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0,str(ROOT/'solution'))
import solver as s


def plot():
    a,b=[s.read_window(ROOT/'environment/assets',k) for k in 'AB']
    change=s.residual(a,b)
    image=s.focus(a,change)
    F=ndi.gaussian_filter(image,2*np.pi/.575)
    F[179:304,179:304]=0
    centre=np.asarray(s.locate(image))
    target=np.asarray(json.loads((ROOT/'tests/gt.json').read_text())['centre_mm'])
    prediction=np.asarray(json.loads((HERE/'visual.json').read_text())['centre_mm'])
    board=np.full((557,1108,3),(34,29,26),np.uint8)
    fg=(238,244,234)
    green=(147,236,123)
    gold=(69,191,255)
    coral=(142,137,254)
    def text(x,y,a,c=fg,r=.50):
        cv.putText(board,a,(x,y),cv.FONT_HERSHEY_SIMPLEX,r,c,1,cv.LINE_AA)
    def dot(x,y,c):cv.circle(board,(x,y),5,c,-1,cv.LINE_AA)
    text(18,29,'A    Direct pulse',fg,.58)
    text(18,298,'B    Registered return',fg,.58)
    for y,f in ((44,a[56]),(312,change[284])):
        g=np.clip(f/(np.percentile(abs(f),99.5)+1e-20),-1,1)
        img=np.clip(127+g[...,None]*[115,80,-120],0,255).astype('uint8')
        board[y:y+210,18:228]=cv.resize(img,(210,210),interpolation=cv.INTER_CUBIC)
    text(18,274,'43.75 us    A01 / tile 24',r=.44)
    text(18,542,'221.88 us    B08 / tile 28',r=.44)
    text(262,29,'C    Scattering focus',fg,.58)
    xr,yr=260,45
    board[yr:yr+483,xr:xr+483]=cv.applyColorMap((255*(F/F.max())**.75).astype('uint8'),cv.COLORMAP_MAGMA)
    cv.rectangle(board,(xr+179,yr+179),(xr+303,yr+303),fg,1,cv.LINE_AA)
    text(xr+191,yr+248,'125 mm ROI',r=.49)
    text(260,548,'9 to 491 mm on both axes. Positive y points down.',r=.46)
    def pixel(pos):return tuple(np.rint(pos-9+[xr,yr]).astype(int))
    for value,color in ((target,green),(centre,gold),(prediction,coral)):
        dot(*pixel(value),color)
    cv.circle(board,pixel(target),25,green,1,cv.LINE_AA)
    text(772,29,'D    Placement error',fg,.58)
    xy=(926,206)
    for r in [10,25]:
        cv.circle(board,xy,r*5,green if r==25 else (96,86,75),1,cv.LINE_AA)
    for value,color in ((target,green),(centre,gold),(prediction,coral)):
        dot(*np.rint(xy+(value-target)*5).astype(int),color)
    text(787,359,'25 mm search radius',green)
    for i,(name,u,color) in enumerate([('Reported impact',target,green),('Image reconstruction',centre,gold),('Blind answer',prediction,coral)]):
        y=393+i*55
        dot(788,y-5,color)
        text(803,y,name,color,.53)
        text(803,y+21,f'({u[0]:.1f}, {u[1]:.1f})    {np.linalg.norm(u-target):.2f} mm',r=.47)
    cv.imwrite(str(HERE/'evidence.png'),board)


if __name__=='__main__':
    plot()
