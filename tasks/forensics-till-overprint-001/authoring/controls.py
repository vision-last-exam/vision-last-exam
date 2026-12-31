"""Allocate the jointly supplied price list by two exact subtotals and OCR edit costs."""
import json,re
from pathlib import Path
from itertools import combinations
from functools import lru_cache
import numpy as np
from scipy.optimize import linear_sum_assignment
U=Path(__file__).resolve().parent
A=U.parent/'environment/assets'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def write(p,x):p.write_text(json.dumps(x,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
def splits(l):
 v=l['amounts_both'];sz=l['U']['length']
 tried=set()
 for ids in combinations(range(len(v)),sz):
  q=tuple(v[j]for j in ids)
  if sum(q)!=l['U']['subtotal'] or q in tried:continue
  tried.add(q)
  yield list(q),[x for j,x in enumerate(v) if j not in ids]
def ocrrows(words,n):
 rows=[[] for _ in range(n)]
 for w in words:
  i=round(((w['y']+w['h']*.5)/2-39)/68)
  if 0<=i<n:rows[i].append((w['x'],re.sub('[^0-9]','',w['t'])))
 return [''.join(v for x,v in sorted(r)) for r in rows]
@lru_cache(None)
def dist(a,b):
 if not a or not b:return len(a)+len(b)
 return min(1+dist(a[1:],b),1+dist(a,b[1:]),(a[0]!=b[0])+dist(a[1:],b[1:]))
def assign(words,vals):
 C=np.array([[min(dist(s,str(v)),dist(s,str(v)+'00')) for v in vals]for s in words])
 i,j=linear_sum_assignment(C)
 return int(C[i,j].sum()),[vals[k]for k in j]
def run():
 records=read(A/'journal.json');gold=read(U.parent/'tests/gt.json')
 raw=read(U/'ocr.json')
 answers={m:{}for m in ['metadata','grayscale','threshold_100','threshold_160','threshold_200']}
 options={}
 for name,l in records.items():
  ab=list(splits(l));options[name]=len(ab)
  answers['metadata'][name+'U'],answers['metadata'][name+'R']=ab[0]
  for h,m in enumerate(list(answers)[1:]):
   r,s=[ocrrows(raw[name+k+str(h)],l[k]['length']) for k in ['U','R']]
   best=None
   for x,y in ab:
    a,px=assign(r,x);b,py=assign(s,y)
    score=(a+b,px,py)
    if best is None or score<best:best=score
   answers[m][name+'U'],answers[m][name+'R']=best[1:]
 report={m:dict(receipts=sum(z[k]==gold[k]for k in gold),lines=sum(sum(a==b for a,b in zip(z[k],gold[k]))for k in gold),reward=int(z==gold)) for m,z in answers.items()}
 return dict(partitions=options,baselines=report),answers
if __name__=='__main__':
 report,answers=run()
 print(json.dumps(report,indent=2))
