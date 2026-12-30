"""Original miniatures. A commission translates the subjects into another medium.
Study and finished panel do not share a texture, pixels or random brush stream.
"""
import random
import cv2, numpy as np
from PIL import Image, ImageDraw
from math import sin,cos,pi

def paint(subject, seed):
    r = random.Random(seed)
    rnd=r.uniform
    # The artists use different grounds, bristle work, roof styles and perspective.
    S = 5
    sky, ink, base, stone, gold, seal = ('#eff7ef','#092663','#92b5c6','#f5f2d1','#d9a053','#ba4734')
    haze,water,leaf = '#c8dfde','#a0c7d3','#285890'
    im=Image.new('RGB',(100*S,100*S), sky)
    bump=Image.new('L', im.size, 10)
    d=ImageDraw.Draw(im)
    h=ImageDraw.Draw(bump)
    def pts(p):
        return [(round(x*S),round(y*S)) for x,y in p]
    def line(p,c=ink,w=.38):
        d.line(pts(p), c, max(1,round(w*S)),joint='curve')
    def shape(p,c,edge=None,w=.4,depth=None):
        d.polygon(pts(p), c)
        if depth is not None: h.polygon(pts(p),depth)
        if edge: line(p+[p[0]],edge,w)
    def circle(x,y,radius,c,edge=None):
        d.ellipse(pts([(x-radius,y-radius),(x+radius,y+radius)]),c,edge,max(1,round(.42*S)))
    def quad(p,c,z,n=12):
        return [((1-t)**2*p[0]+2*(1-t)*t*c[0]+t*t*z[0],
                 (1-t)**2*p[1]+2*(1-t)*t*c[1]+t*t*z[1]) for t in [i/n for i in range(n+1)]]
    bank,story,span=subject//12,subject//3%4+1,subject%3+1
    # Low sun, windblown cloud scrolls, distant ranges.
    sx,sy=rnd(58,82),rnd(13,23)
    circle(sx,sy,rnd(4,7), seal)
    for j in range(21):
        x,y=rnd(0,100),rnd(6,38)
        line([(x,y),(x+rnd(5,26),y)],haze,rnd(.14,.64))
    for j in range(2):
        x=-10
        while x<100:
            a,b=rnd(12,28), rnd(32,49)+j*11
            ridge=quad((x-a,76),(x-a*.2,b-2),(x,b))+quad((x,b),(x+a*.4,b+3),(x+a,76))
            shape(ridge,haze if j==0 else base, base if j==0 else leaf,.23)
            for _ in range(17):
                u=rnd(0,6)
                line([(x+u,b+u+2),(x+u*1.4,b+u+8),(x+u*1.8,b+u+rnd(9,18))],base if not j else haze,.19)
            x+=a
    for i in range(4):
        x,y=rnd(55,91),rnd(22,37)
        line([(x-2,y-.6),(x-1,y-.7),(x,y),(x+2,y-1),(x+3,y-.9)],leaf,.34)
    shape([(0,69),(100,69),(100,100),(0,100)],water)
    for i in range(145):
        x,y=rnd(-10,100),rnd(70,100)
        line([(x,y),(x+rnd(1,12),y)],r.choice([base,leaf,sky]),rnd(.11,.54))
    # Terraces above the water.
    for j in range(9):
        x,y= rnd(-4,40) if j<6 else rnd(86,109),rnd(64,73)
        shape([(x-12,y+10),(x-5,y-2),(x+2,y-3),(x+10,y+1),(x+14,y+10)],leaf,ink,.31)
        for i in range(9):
            dx=rnd(-5,8)
            line([(x+dx,y+1),(x+dx+2,y+4),(x+dx+.5,y+7)],base,.38)
    def pine(x,y,height):
        for _ in range(2):
            a=rnd(-3,4)
            p=[(x,y),(x-2,y-height*.45),(x+a,y-height*.77),(x-1,y-height)]
            line(p,ink,1.14)
            line(p,gold,.19)
        for j in range(12):
            dx,dy=rnd(-9,8),rnd(.4,1.07)
            tx,ty=x+dx,y-height*dy
            line([(x-1,ty+4),(tx,ty)],ink,.7)
            for _ in range(10):
                q,w=tx+rnd(-3,3),ty+rnd(-2,1)
                line([(q-1,w+1),(q,w-1),(q+.6,w+.8)],r.choice([leaf,ink,base]),.88)
    pine(rnd(84,92),70,rnd(16,29))
    pine(rnd(5,11),70,rnd(19,37))
    # Pavilion. Hollow bays, beams, ornamental vertebrae, curved eaves and finial.
    cx=rnd(26,34)
    by=rnd(65,68)
    pitch=rnd(10.9,12.1)
    for tier in range(story):
        rise=by-tier*pitch
        rad=23-tier*2.35+rnd(-.9,.9)
        y=rise-6.4
        width=rad*.64
        shape([(cx-width,y),(cx+width,y),(cx+width,rise),(cx-width,rise)],stone,leaf,.44,95)
        for i in range(5):
            x=cx-width*(.87-.435*i)
            line([(x,y),(x,rise)],seal,.67)
            if i<4:
                line([(x+width*.22,y+.6),(x+width*.22,rise-1.2)],base,width*.23)
        for i in range(2):
            line([(cx-width-1,rise-i),(cx+width+1,rise-i)],ink if not i else gold,.48)
        ridge=rnd(-1,1)
        top=y-(7.3 if tier==story-1 else 6.2)
        tip=y-rnd(3.1,4.7)
        lt=(cx-rad,tip)
        rt=(cx+rad,tip+.45)
        ctr=(cx+ridge,top)
        eave=quad(lt,(cx-1,y+3.05),rt)
        lobe=quad(lt,(cx-rad*.39,y-.88),ctr)+quad(ctr,(cx+rad*.33,y-.6),rt)
        shape(lobe+eave[::-1],ink,ink,.45,200)
        for j in range(3,24):
            line([lobe[j],eave[j//2]],leaf,.14)
        line(lobe,gold,.51)
        line(eave,ink,.82)
        line([(x,y-.62) for x,y in eave],stone,.32)
        for x,t in [lt,rt]:
            line([(x,t),(x,t+2.2)],ink,.32)
            circle(x,t+2.45,.69,seal,ink)
        if tier==story-1:
            line([(cx+ridge,top),(cx+ridge,top-5)],ink,.75)
            for j in range(3):
                circle(cx+ridge,top-1.3-j*1.34,1-.22*j,gold,ink)
    # Causeway. The opening below each voussoir stays in deep shadow.
    low=rnd(85.6,87.4)
    a,b=rnd(18,24),rnd(88,94)
    deck=quad((a-3,low-9),((a+b)/2,low-22),(b+3,low-9),32)
    shape(deck+[(b+3,low),(a-3,low)],stone,ink,.6,81)
    for j in range(0,32,2):
        x,y=deck[j]
        line([(x,y),(x,y-2.8)],ink,.56)
        circle(x,y-2.8,.47,seal)
        line([(x,y+.55),(x-1,low)],base,.4)
    line([(x,y-2.3) for x,y in deck],leaf,.7)
    line([(x,y+1) for x,y in deck],ink,.56)
    for j in range(span):
        w=(b-a)/span
        center=a+(j+.5)*w
        high=11.7 if span==1 else 10 if span==2 else 8.9
        rad=w*.42
        arc=[(center+rad*cos(i*pi/40),low-high*sin(i*pi/40)) for i in range(41)]
        shape(arc,ink,leaf,.7,5)
        line([(x,y-1.05) for x,y in arc],gold,.66)
        line([(x,y+1.75) for x,y in arc[8:-8]],leaf,.6)
        for i in range(8):
            x=center+rnd(-rad,rad)
            line([(x,low+1),(x+rnd(-2,4),low+1)],leaf,.45)
    # Foreground boat, reeds, double ruled frame.
    x=rnd(19,76)
    shape([(x-9,90),(x-6,94),(x+5,94),(x+9,91),(x+5,92),(x-5,92)],ink)
    line([(x+1,93),(x+11,89)],ink,.46)
    shape(quad((x-5,92),(x-2,86),(x+2,92)),gold,ink)
    for x in [5,92]:
        for _ in range(17):
            line(quad((x,97),(x+rnd(-4,4),91),(x+rnd(-7,7),rnd(80,95))),r.choice([ink,leaf,seal]),.5)
    for j,col,w in [(1.2,ink,1.5),(2.6,gold,.6),(3.4,leaf,.3)]:
        line([(j,j),(100-j,j),(100-j,100-j),(j,100-j),(j,j)],col,w)
    if bank:
        im=im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        bump=bump.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    return np.dstack([np.asarray(im),np.asarray(bump)])
