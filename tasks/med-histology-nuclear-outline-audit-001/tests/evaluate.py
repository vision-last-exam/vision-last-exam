import argparse,json
from pathlib import Path
p=argparse.ArgumentParser()
for k in ('gt','pred','reward','report'):p.add_argument('--'+k,required=True)
a=p.parse_args()
def read(p):
 def unique(x):
  d={}
  for k,v in x:
   if k in d:raise ValueError('duplicate')
   d[k]=v
  return d
 return json.loads(Path(p).read_text(),object_pairs_hook=unique)
g=read(a.gt)
try:
 v=read(a.pred);assert type(v)==dict and v.keys()==g.keys()
 assert all(type(c)==str and c in ['A','B','C','D'] for c in v.values())
 n=sum(v[k]==z for k,z in g.items());r={'reward':int(n==len(g)),'correct':n,'total':len(g)}
except Exception as e:r={'reward':0,'correct':0,'total':len(g),'error':str(e)}
Path(a.reward).write_text(str(r['reward'])+'\n');Path(a.report).write_text(json.dumps(r)+'\n');print(json.dumps(r))
