from joint import *
t=np.array(list(json.load(open(task/'tests/gt.json')).values()))
for name in ['direct','white']:
 for j in range(2):
  for fn in [lambda v:v,np.sqrt,np.log1p]:
   s=fn(np.load(name+'.npy')[:,:,j])
   def score(m):
    g=joint(*np.split(m,2)).flatten()
    return m[np.arange(48),g-1].sum(),g
   opt,g=score(s)
   assert np.array_equal(g,t.flatten())
   gaps=[]
   for i,p in enumerate(g):
    m=s.copy();m[i,p-1]=-1e6
    gaps.append(opt-score(m)[0])
   assert min(gaps)>0
   print(name,j,'top1',(s.argmax(1)+1==g).sum(),'min_gap_pct',round(float(min(gaps)/opt*100),5),'weakest',np.where(np.isclose(gaps,min(gaps)))[0]+1)
