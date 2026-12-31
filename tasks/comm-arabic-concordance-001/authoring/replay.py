"""Replay the two concordance trials and check the current grading boundaries."""
import copy
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / 'authoring' / 'trials'
TESTS = ROOT / 'tests'

def read(p):
    return json.loads(p.read_text())

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def evaluate(verifier, raw):
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        if raw is not None:
            (tmp/'answer.json').write_bytes(raw)
        subprocess.run([sys.executable, '-B', verifier, tmp/'answer.json', tmp], check=True)
        report = read(tmp/'report.json')
        assert int((tmp/'reward.txt').read_text()) == report['reward']
        return report

def grade(raw):
    return evaluate(TESTS/'evaluate.py', raw)

def refs(obj):
    return {(q, side, line) for q, pair in enumerate(obj['index'], 1)
            for side, lines in zip('FB', pair) for line in lines}

def compare(version, gt):
    src = EVIDENCE/version
    info = read(src/'run.json')
    pilot = version == 'v6'
    code = (src if pilot else TESTS)/'evaluate.py'
    assert sha((src if pilot else ROOT)/'instruction.md') == info['instruction_sha256']
    assert sha(ROOT/'environment/assets/folio.jpg') == info['input_sha256']['folio.jpg']
    assert sha(TESTS/'gt.json') == info['gt_sha256']
    assert sha(code) == info['verifier_sha256']
    assert sha(src/'answer.json') == info['answer_sha256']
    assert sha(src/'report.json') == info['report_sha256']
    data = (src/'answer.json').read_bytes()
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        shutil.copy(code, tmp/'evaluate.py')
        shutil.copy(TESTS/'gt.json', tmp/'gt.json')
        original = evaluate(tmp/'evaluate.py', data)
    assert original == read(src/'report.json')
    assert original['reward'] == info['reward'] == int((src/'reward.txt').read_text())
    pred = json.loads(data)
    missing = sorted(refs(gt) - refs(pred))
    extra = sorted(refs(pred) - refs(gt))
    result = grade(data)
    assert (result['missing'], result['extra']) == (len(missing), len(extra))
    assert result['register_correct'] == (pred['register'] == gt['register'])
    assert result['reward'] == int(result['register_correct'] and len(missing)+len(extra)<=2)
    m = read(src/'metrics.json')
    assert missing == list(map(tuple,m['omissions'])) and extra == list(map(tuple,m['additions']))
    assert m['references_found'] == len(refs(pred)&refs(gt))
    assert m['queries_exact'] == sum(x==y for x,y in zip(pred['index'],gt['index']))
    print(version, 'as tested', original['reward'], 'current verifier', result)

def controls(g):
    for raw in (None, b'{', b'null', b'[]', b'NaN', b'{"index":[],"index":[]}', b' '*1048577):
        assert grade(raw)['reward'] == 0
    def check(x, reward):
        assert grade(json.dumps(x).encode())['reward'] == reward
    check(g,1)
    for n in (1,2,3):
        x=copy.deepcopy(g)
        for k in range(n):
            x['index'][k][0].pop()
        check(x,int(n<=2))
    x=copy.deepcopy(g)
    x['index'][0][1]=[4]  # one displaced association
    check(x,1)
    x['index'][0][1].append(5)
    check(x,0)
    x=copy.deepcopy(g)
    x['register'][5][5].reverse()
    check(x,0)
    for bad in (True, 1.0, 0, 513):
        x=copy.deepcopy(g)
        x['register'][0][0][0]=bad
        check(x,0)
    for bad in ([3,3],[3,1],[36],[True],[3.0],None):
        x=copy.deepcopy(g)
        x['index'][0][1]=bad
        check(x,0)
    check(dict(g, unexpected=0),0)
    check({'register':g['register']},0)
    print('boundary and invalid-input controls passed')

if __name__=='__main__':
    gt=read(TESTS/'gt.json')
    controls(gt)
    for version in ('v6','v6.1'):
        compare(version,gt)
