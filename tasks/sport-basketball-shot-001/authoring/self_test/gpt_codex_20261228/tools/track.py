from PIL import Image
import numpy as np,json
sets=[range(12,18),range(29,36),range(48,54),range(66,72),range(84,91),range(104,111)]
tracks=[]
for si,inds in enumerate(sets):
 tr=[]
 for n in inds:
  a=np.array(Image.open(f'scratch/frame_{n:03d}.jpg').resize((480,270)))
  if si<4: m=(a[:120,:, :].max(axis=2)<65)
  else:
   b=a[:140].astype(float);m=(b[:,:,0]>b[:,:,1]*1.25)&(b[:,:,1]>b[:,:,2]*1.15)&(b[:,:,0]<180)&(b[:,:,1]<110)
  m[:,:120]=False;m[:,310:]=False
  seen=set(); comps=[]
  for y,x in zip(*np.where(m)):
   if (y,x) in seen:continue
   stack=[(y,x)];seen.add((y,x));c=[]
   while stack:
    q,p=stack.pop();c.append((q,p))
    for q2,p2 in [(q-1,p),(q+1,p),(q,p-1),(q,p+1)]:
     if 0<=q2<m.shape[0] and 0<=p2<480 and m[q2,p2] and (q2,p2) not in seen:seen.add((q2,p2));stack.append((q2,p2))
   if 15<len(c)<300:
    yy,xx=np.array(c).T
    if max(xx)-min(xx)<25 and max(yy)-min(yy)<25:comps.append([round(float(xx.mean()),2),round(float(yy.mean()),2),len(c)])
  print(si+1,n/10,comps)
  if len(comps)>=1:tr.append([n/10,*comps[0][:2]])
 tracks.append(tr)
json.dump(tracks,open('scratch/tracks.json','w'))
