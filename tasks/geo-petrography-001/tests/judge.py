import numpy as np
def scores(a,g):
 if type(a)!=dict or set(a)!=set(g):return
 out={}
 for k,digits in [('A','2345'),('B','458')]:
  if type(a[k])!=list or len(a[k])!=256:return
  if any(type(z)!=str or len(z)!=320 or set(z)-set('0'+digits) for z in a[k]):return
  p,t=[np.frombuffer(''.join(q[k]).encode(),np.uint8) for q in (a,g)]
  out[k]=[]
  for c in digits.encode():
   m=(p==c)&(t!=48);r=t==c
   out[k].append(int((m&r).sum())/int((m|r).sum()))
 return out
def judge(answer,gt):
 s=scores(answer,gt)
 return s is not None and all(min(row)>=.70 and sum(row)>=.85*len(row)-1e-12 for row in s.values())
