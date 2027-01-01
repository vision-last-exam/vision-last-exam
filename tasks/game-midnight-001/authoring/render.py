from PIL import Image,ImageDraw,ImageFilter,ImageFont,ImageChops
from pathlib import Path
import numpy as np,math,random,json,sys
from functools import lru_cache
root=Path(__file__).resolve().parents[1]
selected=json.loads((root/"authoring/selected.json").read_text())
F=Path(sys.argv[1]) if len(sys.argv)>1 else Path('/System/Library/Fonts/Supplemental')
W,H=2400,1600
def font(n,b=True):return ImageFont.truetype(str(F/('Arial Bold.ttf' if b else 'Georgia.ttf')),n)
def text(d,x,y,s,n,c,b=True):d.text((x,y),s,font=font(n,b),anchor='mm',fill=c)
def layer(w,h):return Image.new('RGBA',(w,h))
def paste(im,x,y,ang=0,h=14):
 if props:
  if (game_id==1) or (game_id==2 and y<520):x=W-x
  if game_id==2 and 660<y<760:y+=14
 if ang:im=im.rotate(ang,Image.Resampling.BICUBIC,expand=True)
 X=int(x-im.width/2);Y=int(y-im.height/2)
 if h:
  mask=Image.new('L',(im.width+4*h,im.height+4*h))
  mask.paste(im.getchannel('A'),(2*h,2*h))
  mask=mask.filter(ImageFilter.GaussianBlur(h*.76)).point(lambda i:i*.57)
  base.paste((19,10,7),(X-h,Y-h),mask)
 base.paste(im,(X,Y),im)
def circ(d,x,y,r,col,stroke=None,w=1):
 d.ellipse((x-r,y-r,x+r,y+r),fill=col,outline=stroke,width=w)
def arr(a):return Image.fromarray(np.uint8(np.clip(a,0,255)))
def wood(w,h,clr,seed):
 y,x=np.indices((h,w),dtype=np.float32);r=np.random.default_rng(seed)
 k=y+7*np.sin(x/210+y/50)+4*np.cos(x/87+y/37)+3*np.sin(y/13+x/75)
 v=r.normal(0,1,(h,1)).astype('f')
 a=1+.025*np.cos(k*.3)+.038*np.sin(k*.8)+.065*v[k.astype(int)%h,0]+.024*r.normal(size=x.shape)+.042*np.cos(k*.043)
 return arr(a[:,:,None]*np.array(clr,dtype='f'))
from itertools import product,combinations
props=False
def scene(i):
 global base,d,rng
 rng=random.Random(4792+i*19)
 base=wood(W,H,[104,61,35],87+i)
 d=ImageDraw.Draw(base)
 for k in range(110,H,330):d.line((0,k,W,k),'#40291d',4)
 for p,c in [(46,'#3e2017'),(52,'#d7a563'),(56,'#593823'),(65,'#bf9057'),(69,'#123e3c')]:
  d.rounded_rectangle((p,p,W-p,H-p),96,fill=c)
 for p in (94,104):
  d.rounded_rectangle((p,p,W-p,H-p),68,outline='#b99961',width=2)
 for x in [142,2258]:
  for y in [142,1458]:
   circ(d,x,y,13,'#d4b37b','#664623',3);d.line((x-7,y+6,x+7,y-6),'#71542d',3)
def finish(i):
 Y,X=np.indices((H,W),dtype='f')
 li=1.09-.13*((X-880)/1300)**2-.11*((Y-610)/910)**2
 noise=np.random.default_rng(77+i).normal(0,2.4,(H,W)).astype('f')
 pic=arr(np.array(base)*li[:,:,None]+noise[:,:,None])
 panel(i,pic)
def topo(edges):
 left=set('ABCDEFGHIJ');out='';first=''
 while left:
  pool=sorted(left-{v for u,v in edges if u in left})
  if not pool:return None
  if not out:first=''.join(pool)
  out+=pool[0];left.remove(pool[0])
 return first,out
def candidates(edges):
 return [(v+u,*result) for u,v in edges if (result:=topo((edges-{(u,v)})|{(v,u)}))]
def sticks():
 # Build a set of oblique crossing chords on the playing mat.
 for trial in range(30000):
  rods=[]
  for i in range(10):
   for j in range(250):
    t=rng.uniform(-1.06,1.06);v=np.array([math.cos(t),math.sin(t)])
    m=np.array([rng.uniform(900,1500),rng.uniform(365,1200)])
    a=m-v*768;b=m+v*768
    if not (205<a[0] and b[0]<2195 and min(a[1],b[1])>208 and max(a[1],b[1])<1392):continue
    q=[]
    for c,e,cross in rods:
     if min(math.dist(x,y) for x in (a,b) for y in (c,e))<123:break
     w=(e-c)/1536
     det=v[0]*w[1]-v[1]*w[0]
     def dst(x,y,u):return abs((x[0]-y[0])*u[1]-(x[1]-y[1])*u[0])
     if any(0<np.dot(x-c,w)<1536 and dst(x,c,w)<78 for x in (a,b)) or any(0<np.dot(x-a,v)<1536 and dst(x,a,v)<78 for x in (c,e)):break
     if abs(det)<.001:continue
     f,g=np.linalg.solve(np.stack([v,-w],axis=1),c-a)
     if not(0<f<1536 and 0<g<1536):continue
     if abs(det)<.36 or min(f,g,1536-f,1536-g)<112:break
     pt=a+v*f
     if any(math.dist(pt,z)<113 for _,z in q) or any(math.dist(pt,z)<113 for _,z in cross):break
     q.append((next(jj for jj,r in enumerate(rods) if r[0] is c),pt))
    else:
     for k,pt in q:rods[k][2].append((i,pt))
     rods.append((a,b,q));break
   else:break
  if len(rods)<10:continue
  links={(j,k):p for j,(_,_,cross) in enumerate(rods) for k,p in cross if j<k}
  if len(links)<15:continue
  for _ in range(40):
   seq=rng.sample(range(10),10)
   name=rng.sample(list('ABCDEFGHIJ'),10)
   graph={(name[j],name[k]) if seq.index(j)<seq.index(k) else (name[k],name[j]) for j,k in links}
   if len(topo(graph)[0])>3:continue
   for u,v in sorted(graph):
    bad=(graph-{(u,v)})|{(v,u)}
    if topo(bad) is None and len(candidates(bad))==1:
     return rods,name,seq,links,bad,(u,v)
 raise RuntimeError()
def mikado(i):
 scene(i)
 rods,name,seq,links,bad,(u,v)=sticks()
 imgs={}
 for k in reversed(seq):
  a,b,_=rods[k];x,y=(a+b)/2
  ang=math.degrees(math.atan2(a[1]-b[1],b[0]-a[0]))
  t=layer(1540,38);p=ImageDraw.Draw(t)
  for j in range(34):
   h=int(abs(j-16.5)*3.2)
   clr=tuple(int(c*(.6+.43*math.sin(math.pi*(j+5)/42))) for c in (243,198,122))
   p.line((h,j+2,1539-h,j+2),clr,1)
  for z in [134,1405]:
   for w in (-40,-21,0,21,40):
    p.rectangle((z+w-5,2,z+w+4,35),['#923622','#122839','#33654e'][k%3] if w else '#f7eed2')
  t=t.rotate(ang,Image.Resampling.BICUBIC,expand=True)
  imgs[k]=(t,int(x-t.width/2),int(y-t.height/2))
  paste(t,x,y,0,0)
 # Recompose both rods symmetrically at every crossing.
 for (k,l),pt in links.items():
  if (name[k],name[l]) in bad:k,l=l,k
  X,Y=map(round,pt)
  for rod in (k,l):
   t,x,y=imgs[rod]
   rect=(X-x-56,Y-y-56,X-x+56,Y-y+56);q=t.crop(rect)
   if rod==k:under=q.getchannel('A')
   else:
    shade=Image.new('L',q.size)
    shade.paste(q.getchannel('A'),(2,2))
    shade=ImageChops.multiply(shade.filter(ImageFilter.GaussianBlur(2)),under).point(lambda i:i*.61)
    base.paste((50,22,5),(X-56,Y-56),shade)
   base.paste(q,(X-56,Y-56),q)
 for k,(a,b,_) in enumerate(rods):
  for pt in (a,b):
   x,y=map(round,pt)
   circ(d,x,y,32,'#17282a','#e2be77',3);text(d,x,y,name[k],36,'#fee6b5')
 text(d,1200,1446,'I    /    T H E    B R O K E N    R U L E',24,'#dfc392')
 finish(i)
 return dict(edges=sorted(a+b for a,b in bad),centres={''.join(sorted((name[j],name[k]))):p.tolist() for (j,k),p in links.items()})
cells=list(product(range(4),repeat=3))
lines=set()
for k in cells:
 for delta in product([-1,0,1],repeat=3):
  seq=tuple(tuple(a+t*b for a,b in zip(k,delta)) for t in range(4))
  if seq[-1] in cells and seq[0]<seq[-1]:lines.add(seq)
assert len(lines)==76
def wins(occ,col):
 ans=set()
 for line in lines:
  val=[occ.get(k,'.') for k in line]
  if val.count(col)==4:return None
  if val.count(col)==3 and '.' in val:ans.add(line[val.index('.')])
 return sorted(ans)
def makepos(target,near):
 for _ in range(50000):
  loc=rng.sample(cells,22)
  occ={k:'RY'[i%2] for i,k in enumerate(loc)}
  w=[wins(occ,c) for c in 'RY']
  if all(a and len(a)==1 for a in w) and [abs(a[0][2]-near)+1 for a in w]==target and len(set(k[:2] for k in loc))<=15:return occ
 raise ValueError()
@lru_cache(None)
def bead(r,c):
 y,x=np.indices((r*2+1,r*2+1));x=(x-r)/r;y=(y-r)/r
 z=np.sqrt(np.clip(1-x*x-y*y,0,1));L=np.maximum(0,-.45*x-.65*y+.61*z)
 m=np.array(c)*(.41+.62*L[:,:,None])+(np.maximum(0,-.29*x-.38*y+.878*z)**28)[:,:,None]*118
 m+=np.exp(-((y+.44+x*.17)/.055)**2-((x+.36)/.33)**2)[:,:,None]*105
 m+=np.exp(-((y-.7)/.132)**2)[:,:,None]*19
 a=arr(m).convert('RGBA');a.putalpha(arr((1-np.hypot(x,y))*r*255+128));return a
def qubic(i, reverse_for_audit=False):
 scene(i)
 near=[0,3,3][i-3];occ=makepos(selected[i-3]["values"],near)
 if reverse_for_audit:near=3-near
 dx,dy=[(151,103),(155,96),(146,92)][i-3]
 def xy(x,y,z):return (int(1200+(x-1.5)*356+(z-1.5)*dx),int(800-(y-1.5)*286-(z-1.5)*dy))
 def bar(p,q):
  for w,c in [(17,'#171c19'),(13,'#6b4d2c'),(10,'#b58c53'),(5,'#edd19a')]:
   off=2 if w==5 else 0
   d.line([(x-off,y-off) for x,y in (p,q)],fill=c,width=w)
 def dot(pt,c):
  r=42 if c else 16
  rgb={'R':(239,47,38),'Y':(255,195,27),None:(173,148,104)}[c]
  paste(bead(r,rgb),*pt,0,0)
 # Placed on a reversible tabletop rack, with the farthest plane drawn first.
 for z in ([3,2,1,0] if near==0 else [0,1,2,3]):
  if z!=(3-near):
   for x,y in product(range(4),repeat=2):
    p=xy(x,y,z);q=xy(x,y,z+(1 if near==0 else -1))
    v=np.subtract(p,q);r=41 if (x,y,z+(1 if near==0 else -1)) in occ else 14
    bar(p,tuple(np.round(q+v*r/np.linalg.norm(v)).astype(int)))
  for j in range(4):
   bar(xy(0,j,z),xy(3,j,z));bar(xy(j,0,z),xy(j,3,z))
  for x,y in product(range(4),repeat=2):dot(xy(x,y,z),occ.get((x,y,z)))
 for x in (216,2184):
  for j in range(4):
   paste(bead(47,(234,53,39) if x==216 else (249,184,30)),x,566+j*150,0,12)
 for x,y in [xy(0,0,0),xy(3,3,3)]:
  text(d,x+(-94 if x<1200 else 94),y,'L' if x<1200 else 'U',43,'#f8dda6')
 text(d,1200,1443,'I I    /    T H E    T U R N',24,'#dfc392')
 finish(i)
 return dict(near=near,locations={''.join(map(str,k)):c for k,c in occ.items()},step=[dx,dy])
def tile(p,q):return tuple(sorted((p,q)))
deck=set(combinations(range(7),2))|{(i,i) for i in range(7)}
def paths(visible,unused):
 def rec(k,left,path):
  if k==len(visible):
   yield path;return
  prev=path[-1]
  for nxt in ([visible[k]] if visible[k]!=None else range(7)):
   t=tile(prev,nxt)
   if t in left:yield from rec(k+1,left-{t},path+[nxt])
 return rec(1,deck-set(unused),[visible[0]])
def domino(x,y,l,r,s):
 a=layer(2*s+8,s+12);p=ImageDraw.Draw(a)
 for off,col in [(10,'#694127'),(7,'#a98050'),(4,'#dbbb82'),(1,'#fbedcd')]:
  p.rounded_rectangle((4,off,2*s+4,s+off),s*.094,col)
 p.line((s+4,10,s+4,s-10),'#8e7757',3)
 circ(p,s+4,s/2,s*.045,'#98622a');circ(p,s+3,s/2-1,s*.033,'#e5bf74')
 for j,n in enumerate((l,r)):
  if n==None:continue
  for i in ([0,8,2,6,3,5][:n//2*2]+([4] if n%2 else [])):
   u=(i%3-1)*s*.268+s*(.5+j)+4;v=(i//3-1)*s*.268+s/2
   circ(p,u,v,s*.080,'#aa8e66');circ(p,u,v+1,s*.072,'#122028')
 paste(a,x,y,0,9)
def chip(x,y):
 a=layer(192,192);p=ImageDraw.Draw(a)
 for r,c in [(95,'#1c1a17'),(92,'#bc5825'),(89,'#a63525'),(84,'#e1ba76'),(80,'#af3722'),(67,'#79251d'),(62,'#ce5030')]:circ(p,96,96,r,c)
 for j in range(16):
  t=j*math.pi/8;p.line([(96+r*math.cos(t),96+r*math.sin(t)) for r in (70,84)],'#f5cd91',9)
 p.regular_polygon((96,96,43),6,rotation=30,outline='#f5cb83',width=4)
 p.regular_polygon((96,96,25),6,rotation=0,fill='#edb86c')
 paste(a,x,y,0,10)
def dominoes(i):
 scene(i)
 pat=selected[i-6]["pattern"];rack=selected[i-6]["rack"];chain=selected[i-6]["chain"]
 for j in range(4):
  y=262+238*j
  for l in range(4):
   x=600+400*(l if j%2==0 else 3-l)
   n=j*4+l
   r,s=pat[n:n+2] if j%2==0 else pat[n:n+2][::-1]
   domino(x,y,*(chain[n:n+2] if j%2==0 else chain[n:n+2][::-1]),184)
   for q,val in enumerate([r,s]):
    if val==None:chip(x+92*(q*2-1),y-4)
  direction=1 if j%2==0 else -1
  X=302 if j%2==0 else 2098
  text(d,X,y,'→' if direction>0 else '←',68,'#edc486')
  if j<3:
   X=1970 if j%2==0 else 430
   text(d,X,y+118,'↓',44,'#e0c290')
 d.line((166,1140,2234,1140),'#ac9157',3)
 text(d,1200,1192,'I I I     /     R E S E R V E',25,'#dabb80')
 for j,(r,s) in enumerate(rack):
  x=255+j*172

  domino(x,1334,r,s,80)
 finish(i)
 return dict(pattern=pat,rack=rack)
names=['HARE','LYNX','IBIS']
decoys='SAND WIND STAR FIRE RAIN DUSK MOON WAVE TREE'.split()
slots=[1,2,0,2,0,1,0,2,1]
def glyph(s):
 f=font(206);l,t,r,b=f.getbbox(s)
 m=Image.new('L',(r-l,b-t));ImageDraw.Draw(m).text((-l,-t),s,font=f,fill=255)
 return m.resize((628,133),Image.Resampling.LANCZOS)
def badge(i):
 y,x=np.indices((188,704))
 s=np.zeros(y.shape);v=s.copy()
 for m,w in [(s,names[i%3]),(v,decoys[i])]:
  m[28:161,38:666]=np.asarray(glyph(w).filter(ImageFilter.GaussianBlur(2)))/255
 phase=.85*i
 p=(y+3.1*v+4*np.sin(x/47+phase)+3*np.sin(y/38+x/63+phase))%8.6
 frac=np.clip(4*(2+.68*s-abs(p-4.3))+.5,0,1)[:,:,None]
 return arr(frac*np.array([45,34,25])+(1-frac)*np.array([231,193,123]))
def panel(i,pic):
 row=i//3;col=slots[i]
 x=120+col*2370;y=662+row*1850
 cover.paste(pic.crop((42,42,2358,1558)),(x,y))
 X=x+1158;Y=y+1640
 for a,c in [(4,'#29170c'),(0,'#deb778'),(-6,'#312118')]:
  pen.rounded_rectangle((X-501-a,Y-105-a,X+501+a,Y+105+a),24,fill=c)
 cover.paste(badge(i),(X-352,Y-94))
 for off in (-430,430):
  circ(pen,X+off,Y,20,'#a7804d','#e3c28c',4);pen.line((X+off-10,Y-10,X+off+10,Y+10),'#3c2818',5)
def room():
 global cover,pen
 cover=Image.new('RGB',(7296,6850),'#251817')
 for y in range(0,6850,250):
  cover.paste(wood(7296,250,[74,41,26],y),(0,y))
 pen=ImageDraw.Draw(cover)
 for p in (32,50,73):
  pen.rounded_rectangle((p,p,7295-p,6849-p),64,outline='#c6985c',width=4)
 gold='#eac78b';bone='#fff1cd'
 pen.rounded_rectangle((123,109,7173,578),65,fill='#102f32',outline=gold,width=6)
 text(pen,3648,225,'T H E    M I D N I G H T    C L U B',130,bone,False)
 text(pen,3648,416,'Three founders.   Nine games.   One last train.',76,gold,False)
 for x in (560,6736):
  circ(pen,x,342,199,'#182725',gold,9);circ(pen,x,342,182,None,gold,3)
  for j in range(60):
   t=math.pi*j/30
   pen.line([(x+r*math.cos(t),342+r*math.sin(t)) for r in (145 if j%5==0 else 158,172)],gold,7 if j%5==0 else 3)
  pen.line((x-2,234,x,342,x-87,223),bone,12);circ(pen,x,342,14,gold)
 pen.rounded_rectangle((120,6202,7176,6732),46,fill='#102f32',outline=gold,width=6)
 text(pen,1130,6407,'L O C K E R   0 7',67,gold)
 text(pen,1130,6540,'The last conductor’s key',66,bone,False)
 for j in range(8):
  x=2360+j*367
  pen.rounded_rectangle((x-155,6282,x+155,6652),30,fill='#152120',outline=gold,width=7)
  text(pen,x,6469,'?',176,gold,False)
 text(pen,6118,6410,'A B C D E F G H I J',65,gold)
 text(pen,6118,6542,'1  2  3  4  5  6  7  8  9  10',57,bone)
 states={}
 for i in range(9):
  s=[mikado,qubic,dominoes][i//3](i)
  s.update(seal=names[i%3],column=slots[i]+1)
  states[chr(65+i)]=s;print(i,flush=True)
 cover.save(root/'environment/assets/club.jpg',quality=95,subsampling=0,optimize=True)
 (root/'solution/states.json').write_text(json.dumps(states,indent=2))
if __name__=='__main__':room()
