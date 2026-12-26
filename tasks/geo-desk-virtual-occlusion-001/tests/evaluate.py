import json,sys,math
from pathlib import Path
gtpath,pred,reward,report=map(Path,sys.argv[1:5])
def reject(pairs):
 out={}
 for k,v in pairs:
  if k in out:raise ValueError('duplicate key')
  out[k]=v
 return out
def number(x):
 if type(x) not in (int,float) or not math.isfinite(x):raise ValueError('non-finite or nonnumeric')
 return float(x)
def dist(a,b,n):
 if type(a) is not list or len(a)!=n:raise ValueError('wrong coordinate shape')
 return math.dist([number(x) for x in a],b)
def bad(s):raise ValueError('nonfinite')
gt=json.loads(gtpath.read_text());g=gt['answers'];tol=gt['tolerance'];checks={};err=None
try:
 ans=json.loads(pred.read_text(),object_pairs_hook=reject,parse_constant=bad)
 if type(ans) is not dict or set(ans)!=set(g):raise ValueError('wrong query IDs')
 for k,q in g.items():
  a=ans[k]
  if type(a) is not dict or set(a)!=set(q):raise ValueError('wrong fields '+k)
  metrics={'pixel':dist(a['pixel'],q['pixel'],2),'surface_depth':abs(number(a['surface_depth'])-q['surface_depth']),'clearance':abs(number(a['clearance'])-q['clearance']),'surface_point':dist(a['surface_point'],q['surface_point'],3)}
  checks[k]={j:{'error':d,'limit':tol[j],'passed':d<=tol[j]+1e-9} for j,d in metrics.items()}
  correct=type(a['status']) is str and a['status']==q['status'] and ((a['status']=='front' and number(a['clearance'])>0) or (a['status']=='occluded' and number(a['clearance'])<0))
  checks[k]['status']={'error':int(not correct),'limit':0,'passed':correct}
 exact=all(c['passed'] for q in checks.values() for c in q.values())
except (OSError,ValueError,TypeError,KeyError,OverflowError) as e:exact=False;err=str(e)
reward.parent.mkdir(parents=True,exist_ok=True);reward.write_text(str(int(exact))+'\n')
summary={j:{'passed':sum(q[j]['passed'] for q in checks.values() if j in q),'total':len(g),'max_error':max((q[j]['error'] for q in checks.values() if j in q),default=None)} for j in ['pixel','surface_depth','clearance','surface_point','status']}
report.write_text(json.dumps({'reward':int(exact),'summary':summary,'checks':checks,'error':err},allow_nan=False))
