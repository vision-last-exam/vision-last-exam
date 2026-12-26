import math
def score(a,g):
 hit=pose=0
 for p,q in zip(a,g):
  if p[0]==q[0] and math.dist(p[1:3],q[1:3])<=11+1e-10:
   hit+=1
   pose+=int(p[3]==q[3] and abs((p[4]-q[4]+180)%360-180)<=22+1e-10)
 return hit,pose
def judge(answer,gt):
 if type(answer)!=list or len(answer)!=len(gt):return False
 for p in answer:
  if type(p)!=list or len(p)!=5 or type(p[0])!=str or p[0] not in list('ABCDE'):return False
  if not all(type(p[i]) in (int,float) for i in (1,2,4)):return False
  if not(0<=p[1]<=511 and 0<=p[2]<=511 and type(p[3])==int and p[3] in [0,1] and 0<=p[4]<360):return False
 hit,pose=score(answer,gt)
 return hit>=15 and pose>=12
