import sys,json,re,bisect,math
from pathlib import Path

def inside(mask,x,y,w,h):
    return 0 <= x < w and 0 <= y < h and bisect.bisect_right(mask,y*w+x)%2 == 1

def integer(x):
    if not re.fullmatch(r"-?[0-9]+",x): raise ValueError
    return int(x)

def grade(g,a):
    installed,flag,origin,order,minutes=a
    checks={'inventory':installed==g['state'],'quarantine':flag==g['flag'],
            'source_jobs':origin==g['root'],'downtime':integer(minutes)==g['best']}
    remain=set(g['state'])
    access=True
    for k in order:
        if k not in remain or not any(set(group).isdisjoint(remain) for group in g['access'][k]):
            access=False;break
        remain.remove(k)
    checks['route']=access and set(g['flag']).isdisjoint(remain) and sum(g['cost'][k] for k in order)==g['best']
    return checks

def evaluate(gt,answer):
    lines=answer.strip().splitlines()
    if len(lines)!=1: raise ValueError
    fields=lines[0].split()
    if fields[0]!=next(iter(gt['rows'])): raise ValueError
    checks=grade(gt,fields[1:])
    return dict(reward=int(bool(checks) and all(checks.values())),checks=checks)

if __name__=="__main__":
    p,out=map(Path,sys.argv[1:])
    out.mkdir(parents=True,exist_ok=True)
    gt=json.loads(Path(__file__).with_name("gt.json").read_text())
    try:
        if p.is_symlink() or not p.is_file() or p.stat().st_size>1024: raise ValueError
        report=evaluate(gt,p.read_text("utf8"))
    except (ValueError,IndexError,KeyError,OverflowError,OSError):
        report=dict(reward=0,error="missing or malformed answer")
    (out/"report.json").write_text(json.dumps(report))
    (out/"reward.txt").write_text(str(report["reward"])+chr(10))
