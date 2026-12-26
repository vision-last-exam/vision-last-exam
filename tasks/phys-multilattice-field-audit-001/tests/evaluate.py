from pathlib import Path
import argparse,json
def pairs(a):
 out={}
 for k,v in a:
  if k in out:raise ValueError('duplicate key')
  out[k]=v
 return out
def read(p,expected=None):
 if p.stat().st_size>100000:raise ValueError('oversized')
 d=json.loads(p.read_text(),object_pairs_hook=pairs)
 if type(d)!=dict or set(d)!={'fields'}:raise ValueError('keys')
 allf=d['fields']
 if type(allf)!=dict or len(allf)!=24 or (expected is not None and set(allf)!=set(expected)):raise ValueError('field IDs')
 out={}
 for f,rows in allf.items():
  if type(rows)!=list:raise ValueError('tuple list')
  s=set()
  for x in rows:
   if type(x)!=list or len(x)!=5 or any(type(n)!=int for n in x) or not 0<=x[0]<25 or not 0<=x[1]<6:raise ValueError('tuple')
   t=tuple(x)
   if t in s:raise ValueError('duplicate observation')
   s.add(t)
  out[f]=s
 return out
p=argparse.ArgumentParser()
for k in ['gt','pred','reward','report']:p.add_argument('--'+k,type=Path,required=True)
a=p.parse_args();gt=read(a.gt);total=sum(map(len,gt.values()))
try:
 pred=read(a.pred,gt);tp=sum(len(pred[f]&gt[f]) for f in gt);fp=sum(len(pred[f]-gt[f]) for f in gt);ok=tp==total and fp==0
 rep={'correct':tp,'total':total,'false_positive':fp,'exact_fields':sum(pred[f]==gt[f] for f in gt)}
except (ValueError,TypeError,OSError,RecursionError) as e:ok=False;rep={'correct':0,'total':total,'reason':str(e)}
a.reward.write_text(str(int(ok))+'\n');a.report.write_text(json.dumps(rep)+'\n');print(rep)
