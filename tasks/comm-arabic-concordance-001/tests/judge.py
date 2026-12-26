def judge(answer,gt):
 if type(answer)!=list or len(answer)!=len(gt):return False
 e=0
 for got,want in zip(answer,gt):
  if type(got)!=list or len(got)!=2:return False
  for x,y in zip(got,want):
   if type(x)!=list or len(x)>35 or not all(type(i)==int and 1<=i<=35 for i in x) or x!=sorted(set(x)):return False
   e+=len(set(x)^set(y))
 return e<=2
