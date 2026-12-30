"""Gold decoration for the workshop study. High viewpoint and distinct graphic vocabulary."""
from PIL import Image, ImageDraw
import random, math
import numpy as np

def study(subject, seed):
    S=4
    r=random.Random(seed)
    rnd=r.uniform
    black='#301720'
    red='#762b27'
    silk='#f9d289'
    ochre='#c8873e'
    warm='#994326'
    thin='#c27630'
    im=Image.new('RGB',(100*S,100*S),black)
    d=ImageDraw.Draw(im)
    def pt(p): return [(round(x*S),round(y*S)) for x,y in p]
    def line(p,col=silk,w=.51):
        d.line(pt(p),col,max(1,round(S*w)),joint='curve')
    def shape(p,col,edge=None,w=.55):
        d.polygon(pt(p),col)
        if edge: line(p+[p[0]],edge,w)
    def circle(x,y,a,col,edge=None):
        d.ellipse(pt([(x-a,y-a),(x+a,y+a)]),col,edge,2)
    side,tiers,n=subject//12,subject//3%4+1,subject%3+1
    # Distant sky and flaming pearl among wind clouds.
    for i in range(48):
        x,y=rnd(6,94),rnd(4,87)
        circle(x,y,rnd(.16,.48),r.choice([silk,ochre]))
    for j in range(3):
        x,y=rnd(6,60),rnd(8,30)
        p=[(x,y)]
        for i in range(5):
            x+=rnd(3,7)
            p.extend([(x-2,y-1),(x,y-3),(x+1.4,y-1.5)])
        line(p,thin,.39)
        line([(u,v+1.5) for u,v in p],red,.7)
    # Clouds of waves, seen from above.
    for i in range(9):
        for j in range(8):
            x,y=11.5*j+4+i%2*6,49+i*6
            for k in range(3):
                a=9-k*2.15
                line([(x+a*math.cos(t*.157),y-a*.7*math.sin(t*.157)) for t in range(21)],red if k==0 else warm,.43)
    # A stepped mesa, narrows to the far arch.
    shape([(2,41),(18,49),(42,49),(58,30),(67,14),(96,14),(96,44),(69,51),
           (54,60),(43,79),(23,89),(1,80)],red,thin)
    for i in range(12):
        x=rnd(60,87); y=rnd(16,37)
        line([(x-12,y+15),(x-2,y-3),(x,y-3),(x+8,y+8)],warm,.9)
    for i in range(4):
        x=65+7*i
        y=rnd(12,27)
        line([(x,39),(x,y)],thin,1)
        for j in range(6):
            t=x+rnd(-7,7)
            k=rnd(y,36)
            line([(x,k),(t,k-3)],ochre,.54)
            for _ in range(4):
                circle(t+rnd(-3,3),k-3+rnd(-2,1),rnd(1,2.5),r.choice([red,black]),ochre)
    # A receding causeway, bright stone arches in black retaining wall.
    x0,x1=rnd(28,32),rnd(88,93)
    b=rnd(86,90)
    fall=rnd(.47,.59)
    def at(x,t):return x,b-(x-x0)*fall+t
    shape([at(x0,-17),at(x1,-17),at(x1+3,-11),at(x1+3,1),at(x0,1),
          at(x0-6,-4),at(x0-6,-17)],black,ochre,1)
    shape([at(x0,-15),at(x0-6,-19),at(x1-4,-19),at(x1,-15)],ochre,silk,.44)
    for j in range(21):
        x=x0+(x1-x0)*j/20
        line([at(x-4,-18),at(x,-15)],red,.44)
        if j%2==0:
            line([at(x,-15),at(x,-19)],silk,.93)
            circle(*at(x,-19),.71,silk)
    line([at(x0,-18),at(x1,-18)],silk,.7)
    line([at(x0,-13),at(x1,-13)],silk,.6)
    for j in range(n):
        w=(x1-x0)/n
        x=x0+w*(j+.5)
        arc=[at(x+w*.40*math.cos(t*math.pi/32),-.1-10*math.sin(t*math.pi/32)) for t in range(33)]
        shape(arc,silk,ochre,.57)
        line([(u,v-1.65) for u,v in arc],ochre,.87)
    # The needle tower in three-quarter projection.
    cx=rnd(27,35)
    bottom=rnd(57.5,61.5)
    pitch=rnd(10.0,11.3)
    for i in range(tiers):
        y=bottom-i*pitch
        w=19-i*2.1
        x=cx+w*.2
        outer=[(cx-w,y-10),(cx-w*.43,y-11),(cx,y-14),(cx+w*.6,y-11),(cx+w,y-12)]
        inner=[(cx+w*.85,y-8.5),(x,y-4.7),(cx-w*.82,y-7.6)]
        shape([(cx-w*.56,y-10),(cx+w*.57,y-10),(cx+w*.57,y-2),(x,y+2),(cx-w*.56,y)],black,ochre)
        for j in range(6):
            a=cx+w*(-.5+.19*j)
            line([(a,y-7),(a,y-.42)],warm,.72)
        line([(cx-w*.62,y-1),(x,y+1),(cx+w*.62,y-3)],thin,.9)
        shape(outer+inner,silk,ochre,.65)
        line([(cx,y-13),(x,y-5)],warm,.69)
        line([(cx-w*.93,y-9),(x,y-5.9),(cx+w*.86,y-10)],warm,.61)
        for u,v in [outer[0],outer[-1]]:
            line([(u,v),(u,v+3.3)],ochre,.6)
            circle(u,v+3.3,.72,silk)
    line([(cx,y-13),(cx,y-20)],silk,.82)
    circle(cx,y-17,1.8,ochre,silk)
    # Shell cartouche and quatrefoil bosses.
    for off,c,w in [(1,black,2.4),(2,silk,.51),(3.5,ochre,.62)]:
        line([(off,off),(100-off,off),(100-off,100-off),(off,100-off),(off,off)],c,w)
    for a in (4,96):
        for b in (4,96):
            circle(a,b,2.9,black,ochre)
            circle(a,b,1.58,silk)
    if side: im=im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    return np.asarray(im)
