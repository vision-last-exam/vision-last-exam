from render import *
import sys
sys.path.insert(0,str(root/'solution'))
import solve
s=solve.states
pic=np.asarray(Image.open(root/'environment/assets/club.jpg'))
def window(n):
 x=120+(s[n]['column']-1)*2370;y=662+1850*((ord(n)-65)//3)
 return pic[y-42:y+1558,x-42:x+2358].astype('f')
for n in 'ABC':
 im=window(n);scene(ord(n)-65)
 rods,name,seq,links,bad,key=sticks()
 assert set(s[n]['edges'])==set(u+v for u,v in bad)
 # Compare the actual JPEG to both possible layer orders at each crossing.
 import render
 original=render.sticks;finish_original=render.finish
 def sample(reverse):
  render.sticks=lambda:(rods,name,seq,links,{(b,a) for a,b in bad} if reverse else bad,key)
  render.finish=lambda i:None
  render.mikado(ord(n)-65)
  return np.array(render.base,dtype=float)
 true=sample(False);opposite=sample(True)
 render.sticks=original;render.finish=finish_original
 for label,point in s[n]['centres'].items():
  x,y=map(int,point)
  def crop(m):return m[y-35:y+35,x-35:x+35,:]
  v=crop(im);a=crop(true);b=crop(opposite)
  mask=np.max(abs(a-b),axis=2)>25
  gain=1.09-.13*((x-880)/1300)**2-.11*((y-610)/910)**2
  err=lambda z:np.mean(abs(v-z*gain)[mask])
  assert mask.sum()>20 and err(a)<err(b), (label,err(a),err(b))
 print(n,len(bad),'verified crossings')
for n in 'DEF':
 im=window(n);dx,dy=s[n]['step'];obs={}
 for x,y,z in cells:
  u=int(1200+(x-1.5)*356+(z-1.5)*dx);v=int(800-(y-1.5)*286-(z-1.5)*dy)
  Y,X=np.ogrid[-39:40,-39:40]
  a=im[v-39:v+40,u-39:u+40][X*X+Y*Y<=39*39]
  r,g,b=a.T
  red=((r>2*g)&(r>100)).sum()
  yellow=((g>2*b)&(r>120)&(g>88)&(r<1.60*g)).sum()
  if max(red,yellow)>950:obs[f'{x}{y}{z}']='R' if red>yellow else 'Y'
 assert obs==s[n]['locations'], (n, set(obs.items())^set(s[n]['locations'].items()))
 print(n,solve.rack(s[n]),'verified coloured joints',len(obs))
 # Hold the occupancy and projection fixed. Only change the occlusion order.
 def projected(flip):
  saved=render.panel
  frames=[]
  try:
   render.panel=lambda i,pic: frames.append(np.asarray(pic))
   facts=render.qubic(ord(n)-65, reverse_for_audit=flip)
  finally:
   render.panel=saved
  assert facts["locations"]==obs
  assert facts["near"]==(3-s[n]["near"] if flip else s[n]["near"])
  return frames[0].astype("f")
 intended,other=projected(False),projected(True)
 valid=np.max(abs(intended-other),axis=2)>45
 valid[:42]=False
 valid[-42:]=False
 valid[:,:42]=False
 valid[:,-42:]=False
 def residual(x):return float(np.mean(abs(im[valid]-x[valid])))
 actual,alt=map(residual,[intended,other])
 assert valid.sum()>100 and actual*4<alt,(n,valid.sum(),actual,alt)
 print(n,'depth-sensitive pixels',valid.sum(),'mean absolute RGB error, matching / reversed',round(actual,2),round(alt,2))
# In the stripes, the carrier phase encodes a distractor. Row averaging
# recovers the local dark fraction that encodes the founder.
for i,n in enumerate('ABCDEFGHI'):
 row=i//3;col=s[n]['column']-1
 x=120+2370*col+1158-352;y=662+1850*row+1640-94
 band=pic[y:y+188,x:x+704,0].astype(float)
 def blockmean(img):
  return img[8:180,:].reshape(4,43,704).mean(axis=1)
 signal=blockmean(231-band)
 def correlation(name):
  mask=np.zeros(band.shape);mask[28:161,38:666]=np.asarray(glyph(name))
  return float(np.corrcoef(signal.ravel(),blockmean(mask).ravel())[0,1])
 ranking=sorted(((correlation(q),q) for q in names+decoys),reverse=True)
 assert ranking[0][1]==s[n]['seal'] and ranking[0][0]>ranking[1][0]+0.05,ranking
 print(n,'stripe match',ranking[0][1],round(ranking[0][0],3),'runner-up',ranking[1][1],round(ranking[1][0],3))
for n in 'GHI':
 d=s[n];im=window(n)
 def pair(x,y,size):
  values=[]
  for j in [-1,1]:
   u=x+size*j/2;v=y-5
   pix=lambda a,b:im[round(v+size*.268*a),round(u+size*.268*b)]
   r,g,b=im[round(v),round(u+50)]
   if r>90 and g<135 and r>g*1.45 and size>100:values.append(None);continue
   values.append(sum(pix(a,b)[0]<70 for a,b in product([-1,0,1],repeat=2)))
  return values
 rack=[pair(255+j*172,1334,80) for j in range(12)]
 assert rack==d['rack'],rack
 for i in range(16):
  j,k=divmod(i,4);l=3-k if j%2 else k
  val=pair(600+400*l,262+238*j,184)[::(-1 if j%2 else 1)]
  assert val==d['pattern'][i:i+2],(i,val,d['pattern'][i:i+2])
 print(n,len(solve.tiles(d)),'chains')
print(solve.solve())
