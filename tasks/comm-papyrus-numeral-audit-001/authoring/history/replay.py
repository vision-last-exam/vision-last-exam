"""Replay prior outputs and hashes from this revision without downloading assets."""
from collections import Counter
from pathlib import Path
import hashlib
import json
import subprocess
import sys
import tempfile

H = Path(__file__).resolve().parent
A = H.parent
TASK = A.parent
def read(p):
    return json.loads(p.read_text())
def digest(data):
    return hashlib.sha256(data).hexdigest()

v1 = H / 'v1'
v2 = H / 'v2'
s = (v1/'instruction.md').read_text()
record = read(A/'astra-xhigh/run.json')
assert digest(s.split('\nSave a single regular UTF-8')[0].encode()) == record['instruction_sha256']
diag = read(A/'v1-diagnostic.json')
assert digest((s+diag['suffix']).encode()) == diag['instruction_sha256']
def rows(tag):
    return [list(map(int,r.split())) for r in s.split(tag)[1].split('\n\n')[1].splitlines()]
keys = [r[-1] for r in rows('Key (panel')]
boxes = rows('Queries (157')
def recount(values):
    c = Counter((row[0],v) for row,v in zip(boxes,values))
    return [c[2,k]-c[1,k] for k in keys]
def matches(x,y):
    assert len(x)==len(y)
    return sum(u==v for u,v in zip(x,y))
reference = read(A/'reference.json')['readings']
balance = read(v1/'gt.json')['balance']
assert len(reference)==len(boxes)==157 and recount(reference)==balance
assert matches(read(A/'astra-xhigh/answer.json')['balance'],balance)==19
assert matches(reference,diag['readings'])==146
assert recount(diag['readings'])==diag['balance']
assert matches(balance,diag['balance'])==20
print('V1 19/33. Separate diagnostic 146/157 readings, 20/33 balances, 33/33 agree with recount.')
run = v2/'xhigh-v2'
sources = {k:TASK/k for k in ['environment/Dockerfile','environment/assets/1.jpg','environment/assets/2.jpg','tests/test.sh']}
for k in ['instruction.md','tests/gt.json','task.toml','solution/solve.sh','tests/evaluate.py']:
    sources[k] = v2/(Path(k).name+('' if k in ['instruction.md','tests/gt.json'] else '.txt'))
assert {k:digest(f.read_bytes()) for k,f in sources.items()}==read(run/'tested-files.json')
assert digest((run/'answer.json').read_bytes())==read(run/'run.json')['answer_sha256']
assert read(run/'answer.json')['readings']==reference==read(v2/'gt.json')['readings']
v2_log = (v2/'instruction.md').read_text().split('Merged log in')[1].split('\n\n')[1].split()
v3_log = (TASK/'instruction.md').read_text().split('Damaged log in')[1].split('\n\n')[1].split()
assert len(v2_log)==len(v3_log)==157
assert ['?' if i%4==0 else x for i,x in enumerate(v2_log,1)]==v3_log
with tempfile.TemporaryDirectory() as d:
    subprocess.run([sys.executable,'-B',str(v2/'evaluate.py.txt'),run/'answer.json',d],check=True)
    assert read(Path(d)/'report.json')==read(run/'report.json')
print('V2 157/157. V3 masks exactly the 39 multiples of four.')
