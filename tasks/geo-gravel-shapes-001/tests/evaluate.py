import json,sys,pathlib,math
from decimal import Decimal
P=pathlib.Path
s,log=map(P,sys.argv[1:])
def unique(x):
 if len(x)!=len(dict(x)):raise ValueError
 return dict(x)
def invalid(_):raise ValueError
def numbers(x):
 if type(x)==float and not math.isfinite(x):raise ValueError
 if isinstance(x,list):list(map(numbers,x))
 if isinstance(x,dict):list(map(numbers,x.values()))
def diff(x,g):
 if type(x)!=type(g):return 1
 if type(g)==dict:return len(x.keys()^g.keys())+sum(diff(x[k],g[k]) for k in g.keys()&x.keys())
 if type(g)==list:return abs(len(g)-len(x))+sum(diff(a,b) for a,b in zip(x,g))
 return int(x!=g)
g=json.loads(P(__file__).with_name('gt.json').read_text())
custom=P(__file__).with_name('judge.py').exists()
if custom:from judge import judge
r=dict(reward=0,status='missing')
if s.is_file() and not s.is_symlink():
 r['status']='invalid'
 try:
  if s.stat().st_size>1048576:raise ValueError
  x=json.loads(s.read_text(encoding='utf8'),parse_float=Decimal,object_pairs_hook=unique,parse_constant=invalid)
  numbers(x)
  if custom:ok=judge(x,g)
  else:
   r['mismatches']=diff(x,g)
   ok=r['mismatches']==0
  r.update(reward=int(bool(ok)),status='accepted' if ok else 'rejected')
 except (KeyError,ValueError,TypeError,ArithmeticError,IndexError,AttributeError,RecursionError,OSError,AssertionError):pass
(log/'report.json').write_text(json.dumps(r)+'\n')
(log/'reward.txt').write_text(str(r['reward'])+'\n')
