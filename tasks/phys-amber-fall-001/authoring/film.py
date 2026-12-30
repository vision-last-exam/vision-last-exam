"""Film the seven inspection ports on the descending carriage."""
from pathlib import Path
from math import sin,cos,pi
import subprocess
from plate import *
from mechanics import *

W,V,Z=256,800,2.4
OFFSET=84
WING=169
SEAL=229


def relief(s,x,y,h,angle,L,R,col,edge):
    def p(t,u,d):
        return (x+L*t*cos(angle)-u*R*sin(angle),y+L*t*sin(angle)+u*R*cos(angle),h+d)
    for j in (-1,1):
        line=[p(a,j*b,a) for a,b in ((0,0),(.21,.68),(.52,1),(.8,.6),(1,0))]
        apex=p(.43,.04,3.4)
        for a,b in zip(line,line[1:]):
            s.tri(a,b,apex,col)
        s.line(line,.52,edge)
    s.rod(p(.07,0,0),p(.43,0,3.5),.66,edge)


def cabinet(v,r):
    s=Scene()
    # Recess and opaque brass screen. Only the central channel can be seen.
    s.rect(-54,-38,-42,108,344,0x102832)
    for sign in (-1,1):
        x=sign*32
        s.rect(x-18,-36,18,36,165,DEEP)
        s.rod((sign*13,-36,20),(sign*13,127,20),1.9,BRASS)
        s.rod((sign*49,-36,18),(sign*49,310,18),3.8,GOLD)
        for d in (-1,1):
            s.rod((x+sign*12*d,-36,20),(x+sign*12*d,130,20),.9,SEA)
        for k in range(3):
            y=10+48*k
            circle(s,x,y,23,12,1.2,GOLD,20)
            ornament(s,x,y,24,10,.2*v+.4*k)
            for a in (-1,1):
                relief(s,x,y+a*13,23,pi/2*a,10,4,RED,BRASS)
        s.rod((sign*7,-45,-15),(sign*7,124,-15),1,IRON)
        # Back foil under the hinged petals and sealed drive.
        for yy in [146,190,244,285]:
            for k in range(3):
                a=pi+(-.89+k*.34)
                if sign<0:a=pi-a
                relief(s,sign*46,yy,20,a,17+6*k,4,SEA,BRASS)
    for yy in [-32,-17,121,128,289]:
        s.rod((-54,yy,25),(54,yy,25),2.6,BRASS)
        s.rod((-54,yy+2,27),(54,yy+2,27),.6,CREAM)
    for yy in [28,86]:
        s.rod((-14,yy,21),(14,yy,21),1.5,GOLD)
    s.rect(-48,120,14,96,93,0x122e37)
    s.rect(-48,212,14,96,90,0x172e38)
    for x in (-47,47):
        for y in (128,208,289):
            s.ball((x,y,31),3.5,GOLD)
            s.rod((x-1.5,y-1.5,34),(x+1.5,y+1.5,34),.42,IRON)
    x=16 if v else -16
    s.tri((x-18,WING+29,27),(x+18,WING+29,27),(x,WING,27),BRASS)
    s.rod((x-17,WING+29,27),(x+17,WING+29,27),2,CREAM)
    circle(s,x,WING,27,27.3,1.6,GOLD)
    circle(s,x,WING,27,22.4,.68,BRASS)
    for i in range(12):
        a=i*pi/6
        s.ball((x+24.8*cos(a),WING+24.8*sin(a),28),.9,CREAM)
    circle(s,0,SEAL,27,25,1.8,BRASS)
    circle(s,0,SEAL,27,22,.85,SEA)
    # The base behind the seal stays in the machine.
    ornament(s,0,SEAL,27,13,r*.3)
    return s.buffer


def wing(s,x,u):
    # Counterbalanced torsion axle, direction visible only during the excursion.
    def p(a,b,z):
        return (x+a*cos(u)-b*sin(u),WING+a*sin(u)+b*cos(u),z)
    for j in (-1,1):
        for k in (-1,1):
            a=pi/2*(1-j)+u+j*k*.66
            px,py,_=p(2*j,0,0)
            relief(s,px,py,32,a,19.2,5.0,SEA,GOLD)
        s.rod(p(0,0,36),p(21*j,0,36),1.8,BRASS)
        s.rod(p(0,0,37),p(21*j,0,37),.77,CREAM)
        s.ball(p(21*j,0,38),3.6,IVORY,.9)
    s.ball(p(0,0,38),6.7,GOLD)
    s.ball(p(0,0,42),4.6,RED)
    s.rod(p(0,-3,46),p(0,3,46),.55,CREAM)


def shell(s,dt,no):
    # The spring opens the split halves of a rosette. A central frangible
    # tongue has negligible mass; these are its two rigid, retained leaves.
    t=max(0.,dt)
    for side in (-1,1):
        x=side*(8.7+t*(66+no*3))
        y=SEAL+.5*(G*1000)*t*t
        u=t*side*(2.25+.1*no)
        tilt=t*(9-.4*no)
        def p(a,b,z):
            v=a-8.7*side
            k=v*cos(tilt)-z*sin(tilt)
            return x+k*cos(u)-b*sin(u),y+k*sin(u)+b*cos(u),54+v*sin(tilt)+z*cos(tilt)
        for k in range(6):
            a=-pi/2+k*pi/6
            A=p(1.1*side,0,1)
            L=p(side*17*cos(a),17*sin(a),0)
            M=p(side*21*cos(a+pi/12),21*sin(a+pi/12),0)
            R=p(side*17*cos(a+pi/6),17*sin(a+pi/6),0)
            F=p(side*12*cos(a+pi/12),12*sin(a+pi/12),5)
            for h,(a1,b1) in enumerate(((A,L),(L,M),(M,R),(R,A))):
                s.tri(a1,b1,F,(0xbd3927,0xef6139,0xe69b42,0xf14c32)[h])
            s.line([L,M,R],.75,GOLD)
            s.rod(A,F,.58,GOLD)
            s.ball(F,1.4,CREAM)
        s.rod(p(.55*side,-16,0),p(.55*side,16,0),.55,BRASS)


def view(obj,r,i,f,static):
    s=Scene()
    s.buffer=static.copy()
    t=obj['time'][f]
    elapsed=t-obj['fracture'][r,i]
    v=int(obj['hand'][r,i])
    # Held balls withdraw at reset. Released ones vanish inside the hood
    # before hitting the hidden receiver pockets.
    for j in range(3):
        down=obj['down'][r,i,j]
        y=G*500*max(0,t)**2 if down else -50*np.clip((t-.36)/.09,0,1)
        if y<147:
            x=(j-1)*32
            small=j==2-2*v
            s.ball((x,y,0),6.8 if small else 9.8,WARM,1)
    wing(s,16 if v else -16,obj['rotation'][f,r,i])
    if elapsed<.17:
        shell(s,elapsed,i%5)
    return s.frame(W,V,Z,W/2,OFFSET,m=2)


def film(obj,file):
    cmd=['ffmpeg','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24',
         '-s',f'{W*OBSERVED}x{V}','-r','24','-i','-','-an','-map_metadata','-1',
         '-c:v','libx264','-crf','16','-pix_fmt','yuv420p','-threads','1',
         '-preset','fast','-movflags','+faststart',str(file)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as p:
        for r in range(4,R):
            group=inspect(r)
            static={i:cabinet(int(obj['hand'][r,i]),r) for i in group}
            for f in range(FRAMES):
                row=np.concatenate([view(obj,r,i,f,static[i]) for i in group],axis=1)
                p.stdin.write(row.tobytes())
        p.stdin.close()
        assert p.wait()==0


if __name__=='__main__':
    obj=dict(np.load(sys.argv[1]))
    film(obj,sys.argv[2])
