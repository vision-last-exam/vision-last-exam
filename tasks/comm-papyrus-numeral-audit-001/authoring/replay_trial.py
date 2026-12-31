"""Verify the v3 receipt, conditional solution and all corrections of the observed differences."""
from recover import HERE, TASK, solve
from pathlib import Path
from itertools import combinations,product
from hashlib import sha256
from collections import Counter
import json,subprocess,tempfile,sys

def read(p):
    return json.loads(p.read_text())

trial = HERE/'xhigh-v3'
run = read(trial/'run.json')
for f,h in read(trial/'tested-files.json').items():
    assert sha256((TASK/f).read_bytes()).hexdigest()==h
assert sha256((trial/'answer.json').read_bytes()).hexdigest()==run['answer_sha256']
assert run['completed'] and run['model']=='gpt-6.3-astra' and run['effort']=='xhigh'
assert run['network']=='none' and run['web_search'] is False
with tempfile.TemporaryDirectory() as logs:
    subprocess.run([sys.executable,'-B',str(TASK/'tests/evaluate.py'),str(trial/'answer.json'),logs],check=True)
    assert read(Path(logs)/'report.json')==read(trial/'report.json')
a = read(trial/'readings.json')
ref = read(HERE/'reference.json')['readings']
assert len(ref)==len(a)==157
gold = read(TASK/'tests/gt.json')['gaps']
answers = [sorted(v) for v in read(trial/'answer.json')['gaps']]
assert solve(a)['gaps']==answers
diff = [i for i in range(157) if a[i]!=ref[i]]
assert [i+1 for i in diff]==[20,65,130]
def test(values):
    result=solve(values)
    if not result:
        return None
    return [j for j,(x,y) in enumerate(zip(gold,result['gaps']),1) if x!=y]
repairs=[]
for k in range(4):
    for changes in combinations(diff,k):
        values=a.copy()
        for i in changes:values[i]=ref[i]
        missed=test(values)
        assert (missed==[])==(k==3)
        repairs.append(dict(corrected=[i+1 for i in changes],missed=missed))
variants=[]
for labels in product((300,600,900),repeat=3):
    values=ref.copy()
    for i,v in zip(diff,labels):values[i]=v
    variants.append(dict(values=labels,missed=test(values)))
print(json.dumps(dict(repairs=repairs,limited_three_class_variants=variants),indent=1))
