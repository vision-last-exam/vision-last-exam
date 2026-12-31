"""Mutation tests on admissible set orders and output mistakes."""
import json, subprocess, sys, tempfile
from pathlib import Path
task = Path(__file__).resolve().parents[1]
gt = json.loads((task/'tests/gt.json').read_text())['gaps']
sys.path.insert(0, str(task/'tests'))
from evaluate import grade
with tempfile.TemporaryDirectory() as tmp:
    def check(text, expected):
        dest = Path(tmp)/'answer.json'
        if text is not None:
            dest.write_text(text)
        subprocess.run([sys.executable,'-B',str(task/'tests/evaluate.py'),dest,tmp],check=True)
        result = json.loads((Path(tmp)/'report.json').read_text())
        assert int((Path(tmp)/'reward.txt').read_text()) == result['reward'] == expected
    check(None,0)
    for b in (gt, [row[::-1] for row in gt]):
        check(json.dumps({'gaps':b}),1)
    for b in (gt[:-1],gt+[gt[-1]],[[True]]+gt[1:],[[1.0]]+gt[1:],[gt[0]*2]+gt[1:],[[]]+gt[1:],
              [[x[0]] for x in gt], [[999]]+gt[1:]):
        check(json.dumps({'gaps':b}),0)
    check('{"gaps": [],"gaps":'+json.dumps(gt)+'}',0)
tested=0
for i,group in enumerate(gt):
    for bad in [group+[999]]+[group[:j]+group[j+1:] for j in range(len(group))]:
        altered=gt.copy()
        altered[i]=bad
        r=grade({'gaps':altered},{'gaps':gt})
        assert not r or sum(r.values())==len(gt)-1
        tested+=1
print('Set order invariance and malformed cases passed. Rejected all',tested,'single-value additions and omissions.')
