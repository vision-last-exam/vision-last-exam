from pathlib import Path
import json,os

def unique(pairs):
    out={}
    for k,v in pairs:
        if k in out:
            raise ValueError("duplicate")
        out[k]=v
    return out

def verify(p):
    if not p.is_file() or p.stat().st_size>8192:
        return 0
    a=json.loads(p.read_text(encoding="utf-8"),object_pairs_hook=unique)
    if type(a) is not dict or set(a)!={"A","B"}:
        return 0
    for v in a.values():
        if type(v) is not list or len(v)!=24 or any(type(i) is not int or not 1<=i<=32 for i in v) or len(set(v))!=24:
            return 0
    return int(a==json.loads(Path(__file__).with_name("gt.json").read_text()))

log=Path(os.getenv("VLE_LOG_DIR","/logs/verifier"))
log.mkdir(exist_ok=True,parents=True)
try:
    score=verify(Path(os.getenv("VLE_WORKSPACE_DIR","/workspace"))/"answer.json")
except (OSError, ValueError, RecursionError, OverflowError):
    score=0
(log/"reward.txt").write_text(str(score))
(log/"report.json").write_text(json.dumps({"reward":score}))
