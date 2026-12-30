import numpy as np,json
tracks=json.load(open('scratch/tracks.json'))
for i,tr in enumerate(tracks):
 tr=np.array(tr);t=tr[:,0]-tr[0,0];x=tr[:,1];y=tr[:,2]
 A=[];v=[]
 for tt,xx,yy in zip(t,x,y):
  A += [[1,tt,0,0,0,-tt*xx],[0,0,1,tt,tt*tt,-tt*yy]];v += [xx,yy]
 e,f,a,b,c,d=np.linalg.lstsq(A,v,rcond=None)[0]
 rimy=[124,145,124,97,176,176][i]
 roots=np.roots([c,b-rimy*d,a-rimy]);tt=max(roots)
 xx=(e+f*tt)/(1+d*tt)
 print(i+1,'pred x',round(xx,1),'rim x',[285,218,285,260,262,263][i],'cross t',round(tt+tr[0,0],2),'d',round(d,2))
