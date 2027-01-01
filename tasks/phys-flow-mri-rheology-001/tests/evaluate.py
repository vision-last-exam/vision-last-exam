"""Binary grading of the independent rheometry curve, with per-rate evidence."""
import argparse, json, math
from pathlib import Path
KEYS=('50','75','125','175')
TOLS=dict(zip(KEYS,(3.0,2.6,2.3,2.1)))
def pairs(p):
 d={}
 for k,v in p:
  if k in d or k.strip()!=k: raise ValueError('duplicate or padded key')
  d[k]=v
 return d
def constant(x): raise ValueError('nonstandard constant')
def load(p):
 if not p.is_file() or p.is_symlink() or p.stat().st_size>65536: raise ValueError('missing, oversized or symlink')
 d=json.loads(p.read_text(encoding='utf-8'),parse_constant=constant,object_pairs_hook=pairs)
 if type(d) is not dict or set(d)!={'viscosity_mpa_s'}: raise ValueError('wrong root')
 v=d['viscosity_mpa_s']
 if type(v) is not dict or set(v)!=set(KEYS): raise ValueError('wrong keys')
 if any(type(x) not in (int,float) or not math.isfinite(x) or x<=0 for x in v.values()): raise ValueError('invalid number')
 return v
def grade(gt,pred):
 report={'reward':0,'valid':False,'correct':0,'total':4}
 try:
  g=load(gt);p=load(pred)
  matches={k:abs(p[k]-g[k])<=TOLS[k] or math.isclose(abs(p[k]-g[k]),TOLS[k],rel_tol=0,abs_tol=1e-12) for k in KEYS}
  report.update(valid=True,correct=sum(matches.values()),per_rate=matches,reward=int(all(matches.values())))
 except (OSError,ValueError,UnicodeError,TypeError,RecursionError,OverflowError):report['reason']='invalid or missing answer'
 return report
def main():
 p=argparse.ArgumentParser();
 for f in ['gt','pred','reward','report']:p.add_argument('--'+f,type=Path,required=True)
 a=p.parse_args();r=grade(a.gt,a.pred);a.reward.parent.mkdir(parents=True,exist_ok=True);a.report.parent.mkdir(parents=True,exist_ok=True);a.reward.write_text(str(r['reward'])+'\n');a.report.write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
if __name__=='__main__':main()
