import json,sys,pathlib,math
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
def assess(x,gt):
 if type(x)!=dict or set(x)!=set(gt):raise ValueError
 reg=x['register']
 if type(reg)!=list or len(reg)!=16:raise ValueError
 ids=[]
 for row in reg:
  if type(row)!=list or len(row)!=16:raise ValueError
  for pair in row:
   if type(pair)!=list or len(pair)!=2 or any(type(v)!=int for v in pair):raise ValueError
   ids.extend(pair)
 if sorted(ids)!=list(range(1,513)):raise ValueError
 idx=x['index']
 if type(idx)!=list or len(idx)!=len(gt['index']):raise ValueError
 missing=extra=0
 for lines,target in zip(idx,gt['index']):
  if type(lines)!=list or len(lines)!=2:raise ValueError
  for got,want in zip(lines,target):
   if type(got)!=list or len(got)>35 or any(type(v)!=int or not 1<=v<=35 for v in got) or got!=sorted(set(got)):raise ValueError
   missing+=len(set(want)-set(got))
   extra+=len(set(got)-set(want))
 exact=reg==gt['register']
 return dict(register_correct=exact,missing=missing,extra=extra),exact and missing+extra<=2
g=json.loads(P(__file__).with_name('gt.json').read_text())
r=dict(reward=0,status='missing')
if s.is_file() and not s.is_symlink():
 r['status']='invalid'
 try:
  if s.stat().st_size>1048576:raise ValueError
  x=json.loads(s.read_text(encoding='utf8'),object_pairs_hook=unique,parse_constant=invalid)
  numbers(x)
  details,ok=assess(x,g)
  r.update(details)
  r.update(reward=int(bool(ok)),status='accepted' if ok else 'rejected')
 except (KeyError,ValueError,TypeError,ArithmeticError,IndexError,AttributeError,RecursionError,OSError,AssertionError):pass
(log/'report.json').write_text(json.dumps(r)+'\n')
(log/'reward.txt').write_text(str(r['reward'])+'\n')
