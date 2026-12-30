"""Two independent drawing vocabularies. All curves are authored for this cabinet."""
from PIL import Image, ImageDraw, ImageOps
import math
import random

def cubic(a,b,c,d):
    for i in range(12):
        t=i/12
        u=1-t
        yield tuple(x*u**3+3*y*u*u*t+3*z*u*t*t+w*t**3 for x,y,z,w in zip(a,b,c,d))
    yield d

class Brush:
    def __init__(self,img,x=0,y=0,k=1):
        self.d=ImageDraw.Draw(img)
        self.x,self.y,self.k=x,y,k
    def pts(self,p):
        return [(round(self.x+x*self.k),round(self.y+y*self.k)) for x,y in p]
    def path(self,p,f=None,w=0.65,c='#132932'):
        outlines=[]
        for i in range(0,len(p)-3,3):
            outlines.extend(cubic(*p[i:i+4]))
        self.poly(outlines,f,w,c)
    def poly(self,p,f=None,w=0.65,c='#132932'):
        pts=self.pts(p)
        if f:
            self.d.polygon(pts,fill=f)
            pts.append(pts[0])
        if w:
            self.d.line(pts,fill=c,width=max(1,round(w*self.k)),joint='curve')
    def oval(self,x,y,w,h,c,pen=None):
        self.d.ellipse(self.pts([(x-w,y-h),(x+w,y+h)]),fill=c,outline=pen,
                       width=max(1,round(.65*self.k)))
    def line(self,p,c,w=1):
        self.poly(p,None,w,c)

ink='#1a343e'
pearl='#fff4d1'
ochre='#d79139'
coral='#c0462a'
jade='#458385'
navy='#174854'
iron='#2d4248'

def enamel_crane(d,r):
    # Rising, with one black-tipped wing lifted against the sun.
    for x,y in [(16,81),(25,91)]:
        d.line([(54,71),(35,y-3),(x,y),(x-4,y+4)],ink,1.8)
        d.line([(x,y),(x-3,y)],ink,.9)
    d.poly([(37,57),(14,50),(28,67),(46,70)],navy)
    d.path([(27,77),(36,53),(56,53),(67,60),(88,61),(52,38),(73,28),
            (57,47),(93,56),(75,68),(66,75),(49,78),(27,77)],pearl,1.4)
    d.path([(54,68),(30,62),(14,40),(23,18),(27,37),(56,28),(58,62)],jade,1.2)
    for i in range(6):
        x,y=21+6*i,18+2*i+r.uniform(-3,3)
        d.path([(41+i*3,57+i),(x+1,y+20),(x-3,y+7),(x,y),
                (x+5,y+13),(52+i*2,41),(60,62)],ink if i<2 else pearl,.9)
    d.path([(44,56),(47,42),(62,45),(61,66),(61,61),(55,55),(44,56)],pearl)
    for i in range(4):
        d.path([(40+i*5,59+i),(44+i*4,65),(47+i*4,66),(50+i*4,60)],None,1,navy)
    d.oval(73,28,6,5,pearl,ink)
    d.poly([(77,27),(94,26),(77,31)],ochre,.9)
    d.oval(72,24,4,2,coral)
    d.oval(75,28,1.4,1.4,ink)
    d.path([(72,29),(65,29),(65,35),(63,39)],None,1.5,ink)

def enamel_carp(d,r):
    # A turning carp, whiskers, paired fins and a fan tail.
    d.path([(48,77),(27,82),(22,66),(14,55),(31,53),(41,58),(48,77)],coral,1)
    d.path([(55,76),(43,89),(24,92),(15,82),(38,72),(36,68),(55,76)],ochre,1)
    d.path([(41,53),(14,40),(32,27),(46,17),(46,28),(68,31),(69,43)],coral,1)
    d.path([(43,79),(48,65),(23,54),(39,36),(58,19),(77,22),(85,29),
            (83,53),(69,64),(60,65),(53,70),(50,72),(43,79)],ochre,1.5)
    d.path([(42,75),(54,65),(68,59),(74,49),(69,66),(57,65),(42,75)],pearl)
    for j in range(3):
        for i in range(4-j):
            x,y=38+7*i+j*3,40+7*j-3*i
            d.path([(x,y),(x-2,y+8),(x+6,y+8),(x+8,y+2)],None,.9,ink)
    d.path([(55,27),(52,48),(69,57),(78,49),(83,43),(87,32),(85,29),
            (74,21),(63,24),(55,27)],coral,1)
    d.path([(61,47),(80,53),(83,70),(77,73),(73,62),(60,59),(61,47)],ochre,1.2)
    d.oval(72,34,5,5,pearl,ink)
    d.oval(73,34,2.8,2.8,ink)
    d.path([(76,43),(85,45),(89,36),(85,34)],None,1,ink)
    d.path([(80,28),(70,18),(86,17),(86,11)],None,1.1,ink)
    d.path([(84,29),(96,26),(90,38),(91,42)],None,1,ink)
    for y in (66,73,84):
        d.line([(39,74),(25,y)],ink,.6)

def enamel(kind,r,pal):
    global ochre,coral,pearl,jade
    # A silk ground and individually laid wave, spray and flower ornament.
    bg,sun,sea=pal
    im=Image.new('RGB',(400,448),bg)
    d=Brush(im,k=4)
    sx=r.randint(36,63)
    d.oval(sx,r.randint(31,52),29,29,sun)
    for j in range(9):
        x,y=r.randint(5,82),r.uniform(14,84)
        d.line([(x,y),(x+r.randint(4,13),y)],pearl,1.4)
    for y in (83,92,100):
        for x in range(-10+r.randrange(9),114,16):
            for j in range(4):
                d.path([(x-12,y+j*2),(x-5,y+j*2-13),(x+5,y+j*2-13),(x+12,y+j*2)],None,1.4,sea)
    # Rotate and reverse the hand-set appliqué, preserving the scene's horizon.
    layer=Image.new('RGBA',(400,448))
    original=ochre,coral,pearl,jade
    # Different dyers take commissions for either hero. No fixed red or white animal.
    accent=r.choice(['#F1CD76','#D16A36','#DCA462','#FFF4CD','#BFD3AD','#AFDDD0'])
    body=r.choice(['#DE9F57','#FFF1BF','#cf693c','#ABBC76','#3E8D83','#e89654'])
    ochre,coral,pearl,jade=body,accent,body,accent
    g=Brush(layer,0,16,4)
    (enamel_crane,enamel_carp)[kind](g,r)
    ochre,coral,pearl,jade=original
    layer=layer.rotate(r.uniform(-62,62),Image.Resampling.BICUBIC,center=(200,215))
    if r.randrange(2):
        layer=ImageOps.mirror(layer)
    im.paste(layer,(r.randrange(-10,11),r.randrange(-20,9)),layer)
    d=Brush(im,k=4)
    for side in [0,1]:
        x=5+side*90
        d.line([(x,2),(x,110)],navy,.7)
        d.line([(x+3-6*side,2),(x+3-6*side,110)],ochre,.6)
        for y in range(5,110,8):
            d.oval(x,y,1.6,1.6,ochre)
    for y in [6,105]:
        d.line([(0,y),(100,y)],navy,1.4)
        for x in range(0,100,6):
            d.line([(x,y-2),(x+3,y+2),(x+6,y-2)],ochre,.85)
    return im.resize((288,320),Image.Resampling.LANCZOS)

def print_hero(d,kind,r):
    # The block cutter depicts a descending bird and a fish facing downstream.
    if not kind:
        for j in (0,5):
            d.line([(68,49+j),(79,51+j),(91,41+j),(94,42+j)],ink,2)
        d.path([(51,56),(65,52),(72,24),(92,25),(85,37),(89,43),(70,54)],ink)
        d.path([(14,75),(34,70),(15,41),(36,39),(46,35),(49,48),(74,43),
                (78,68),(49,76),(40,57),(25,39),(39,74),(14,75)],pearl,1.8,ink)
        d.path([(41,48),(38,20),(61,27),(68,9),(74,27),(68,48),(54,56)],ochre,1.5)
        for i in range(6):
            x,y=33+5*i,24-i*2+r.randint(-3,4)
            d.path([(x,y),(x+1,y+8),(57,51),(61,48),(55,47),(x+11,y+4),(x,y)],ink)
        d.path([(46,63),(61,82),(79,67),(85,83),(84,62),(73,57),(57,54)],ink)
        d.oval(17,73,6,5,ink)
        d.oval(15,72,1.4,1.4,pearl)
        d.poly([(14,75),(3,91),(20,77)],ochre)
        d.oval(18,69,4,2,coral)
    else:
        d.poly([(61,47),(74,32),(89,26),(81,51),(92,65),(76,62)],ink)
        d.path([(39,43),(37,28),(51,16),(64,18),(60,23),(66,32),(62,44)],ink)
        d.path([(9,65),(21,32),(48,23),(73,44),(68,54),(54,71),(43,71),
                (30,75),(18,73),(9,65)],pearl,1.8)
        d.path([(10,64),(19,42),(36,38),(32,41),(40,52),(39,61),(31,72),
                (18,73),(15,71),(10,64)],ink)
        d.oval(22,57,5,5,pearl)
        d.oval(21,57,3,3,ink)
        d.path([(34,64),(41,61),(57,73),(52,85),(46,78),(37,76),(34,64)],ochre,1.3)
        d.path([(14,64),(2,64),(5,78),(11,79)],None,1.4)
        d.path([(14,67),(18,85),(24,85),(29,85)],None,1.4)
        for y in (39,47,55):
            for x in range(39,60,7):
                d.path([(x,y),(x+8,y),(x+8,y+8),(x,y+8)],None,1.1)
        d.line([(11,65),(23,65)],pearl,1)

def cartouche(kind,r):
    layer=Image.new('RGBA',(400,400))
    d=Brush(layer,k=4)
    global ochre,pearl,ink
    old=ochre,pearl,ink
    if r.randrange(2): ochre,pearl=pearl,ochre
    ink=r.choice(['#194054','#9e3424','#1a343e','#46716a'])
    print_hero(d,kind,r)
    ochre,pearl,ink=old
    if r.randrange(2):
        layer=ImageOps.mirror(layer)
    return layer.rotate(r.uniform(-41,41),Image.Resampling.BICUBIC)

def woodcut(n,seed):
    """A miniature in a separate book of designs, using its own perspective."""
    r=random.Random(seed)
    h,p,a,m,f=map(int,f'{n:05b}')
    im=Image.new('RGB',(1600,1280),'#f1dab3')
    d=Brush(im,k=4)
    d.oval(194,143,146,137,'#eacaa0')
    d.oval(r.randint(82,318),r.randint(72,116),49,49,'#d8845e')
    for i in range(52):
        x,y=r.randint(0,378),r.randint(20,260)
        d.line([(x,y),(x+r.randint(5,73),y)],'#f7e5bd',r.uniform(1,3))
    d.poly([(0,241),(105,222),(168,243),(320,232),(400,238),(400,320),(0,320)],'#8bafa8',0)
    for i in range(65):
        x,y=r.randrange(380),r.randrange(239,317)
        d.line([(x,y),(x+20,y-1),(x+23,y-3),(x+46,y-4)],pearl,1.3)
    for x,y,w,hh,thing in [(115,72,85,112,f),(198,29,107,146,m),(296,79,82,100,a)]:
        x+=r.randint(-5,5)
        y+=r.randint(-8,8)
        d.line([(x+5,254),(x-5,y-16)],ink,4)
        d.oval(x-5,y-16,4,4,ochre,ink)
        d.poly([(x-6,y-13),(x+30,y-6),(x+17,y-5),(x+34,y+2),(x-5,y)],coral)
        d.line([(x-4,y-6),(x-83,239)],iron,1)
        d.line([(x-4,y-6),(x+70,253)],iron,1)
        t,b=y,y+hh
        l,u=x-w*.49,x+w*.49
        d.path([(l,t),(x,t+2),(x,t-2),(u,t-3),(u-10,t+hh*.3),(u-5,b-19),(u+5,b),
                (x,b-6),(x,b+2),(l-4,b+3),(l+5,b-18),(l-13,t+21),(l,t)],'#ffedbc',1.6)
        d.line([(l-5,t+2),(u+4,t-2)],ink,3)
        for z in [t+9,b-10]:
            d.line([(l,z),(u,z-3)],coral,1.8)
            d.line([(l,z-3),(u,z-6)],ink,.7)
        q=cartouche(thing,r).resize((int(w*3.8),int(hh*3.3)),Image.Resampling.LANCZOS)
        im.paste(q,(int((l+2)*4),int((t+hh*.09)*4)),q)
    # The aft music pavilion.
    d.poly([(283,244),(283,195),(353,194),(353,242)],pearl,1.6)
    for x in [284,291,347,353]:
        d.line([(x,191),(x,241)],ink,3)
    d.path([(271,191),(291,205),(305,174),(318,170),(331,176),(352,198),(365,186),
            (356,197),(290,205),(271,191)],ink,2)
    d.oval(318,169,4,4,ochre,ink)
    if p:
        d.oval(319,219,20,18,coral,ink)
        d.oval(318,218,15,15,pearl,ink)
        d.oval(318,218,10,10,ochre,ink)
        d.oval(318,218,4,4,ink)
        d.line([(297,233),(334,205)],ink,1.7)
    else:
        d.line([(318,196),(318,208)],ink,2)
        d.oval(318,232,4,4,coral,ink)
        d.path([(298,229),(309,217),(298,208),(318,204),(333,206),(327,218),(337,228)],ochre,2)
        d.line([(298,229),(337,228)],ink,3.3)
        d.line([(306,218),(330,218)],ink,2)
    d.path([(44,215),(110,254),(286,237),(366,222),(355,249),(329,268),(303,267),
            (251,268),(107,286),(77,263),(61,249),(53,232),(44,215)],ink,1)
    d.path([(53,227),(98,258),(274,245),(355,232)],None,4,coral)
    for x in range(93,333,13):
        d.oval(x,255-0.052*(x-180),3.4,3.4,ochre)
    # Carved figurehead.
    if h:
        d.path([(77,242),(78,223),(69,205),(35,206),(18,210),(11,224),(29,231),
                (38,237),(49,238),(77,242)],ochre,2)
        d.poly([(42,207),(48,189),(74,204),(70,220)],coral,1)
        d.oval(37,218,7,7,pearl,ink)
        d.oval(35,218,4,4,ink)
        d.path([(20,224),(0,216),(11,243),(22,238)],None,1.6)
        d.path([(21,229),(21,255),(38,242),(36,249)],None,1.6)
        for i in range(3):
            d.path([(49+i*5,211),(45+i*5,218),(45+i*5,228),(51+i*5,233)],None,1.5)
    else:
        d.path([(78,243),(33,230),(80,181),(39,186),(84,162),(61,218),(84,251)],pearl,2)
        d.oval(43,182,13,10,pearl,ink)
        d.oval(42,175,9,4,coral,ink)
        d.poly([(33,181),(4,209),(40,189)],ochre,1.4)
        d.oval(41,182,3,3,ink)
    for i in range(7):
        x,y=r.randint(22,315),r.randint(271,296)
        d.path([(x,y),(x+32,y-20),(x+51,y+10),(x+70,y-9)],None,1.6,pearl)
    for k,c in [(5,ink),(9,coral)]:
        d.line([(k,k),(400-k,k),(400-k,320-k),(k,320-k),(k,k)],c,1)
    return im.resize((600,480),Image.Resampling.LANCZOS)

if __name__=='__main__':
    import sys,json
    book=json.load(open(sys.argv[1]))
    for i,n in enumerate(book['suite']):
        woodcut(n,book['seed']*100+i).save(f'print{i}.png')
