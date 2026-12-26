import json
import os
import stat
from decimal import Decimal
from pathlib import Path

def valid(a, b):
    if isinstance(b, list):
        return isinstance(a,list) and len(a)==len(b) and all(valid(x,y) for x,y in zip(a,b))
    if type(b) is int:
        return type(a) is int and a == b
    return type(a) in (int,Decimal) and b - Decimal("0.13") <= a <= b + Decimal("0.13")

def evaluate():
    fd = os.open("/workspace/answer.json",os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as f:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            return False
        data = f.read(65537)
    if len(data)>65536:
        return False
    expected = json.loads(Path(__file__).with_name("gt.json").read_text(),parse_float=Decimal)
    return valid(json.loads(data.decode("utf8"),parse_float=Decimal),expected)

try:
    passed = evaluate()
except Exception:
    passed = False
logs = Path("/logs/verifier")
logs.mkdir(exist_ok=True,parents=True)
(logs/"report.json").write_text(json.dumps({"passed":passed}))
(logs/"reward.txt").write_text(str(int(passed)))
