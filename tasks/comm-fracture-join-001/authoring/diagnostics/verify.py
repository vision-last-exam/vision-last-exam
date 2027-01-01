"""Exercise the evaluator on all legal answers and malformed files."""
from pathlib import Path as P
import json,runpy,tempfile,itertools,os
t=P(__file__).resolve().parents[2]
judge=t/'tests/evaluate.py'
all_answers=[dict(mate=k,turn=q,third=z)for k,q,z in itertools.product('ABCDEFGH',(0,90,180,270),'LMR')]
with tempfile.TemporaryDirectory() as tmp:
    f=P(tmp)/'answer.json'
    os.environ.update(VLE_WORKSPACE_DIR=tmp,VLE_LOG_DIR=tmp)
    def grade(raw):
        if f.exists() or f.is_symlink():f.unlink()
        if raw is None:pass
        elif raw=='link':f.symlink_to(t/'tests/gt.json')
        else:f.write_bytes(raw)
        runpy.run_path(str(judge),run_name='__main__')
        r=json.loads((P(tmp)/'report.json').read_text())
        assert float((P(tmp)/'reward.txt').read_text())==r['reward']
        return r['reward']
    hits=[a for a in all_answers if grade(json.dumps(a).encode())]
    gold=json.loads((t/'tests/gt.json').read_text())
    assert hits==[gold]
    malformed=[None,'link',b'',b'null',b'{}',b'[]',b'[]\n{}',b'\xff',b'\xef\xbb\xbf'+json.dumps(gold).encode(),b' '*4097+json.dumps(gold).encode(),b'{"turn":270,"turn":270,"mate":"F","third":"L"}',b'{"mate":"F","third":"L","turn":NaN}']
    for k in gold:
        malformed.append(json.dumps({n:v for n,v in gold.items() if n!=k}).encode())
        for v in (None,False,True,[],{},'',' '+str(gold[k]),str(gold[k])+' ',0,-1):
            malformed.append(json.dumps({**gold,k:v}).encode())
    for pair in [dict(turn='270'),dict(turn=270.),dict(turn=-90),dict(extra=0),dict(mate='f'),dict(third='l')]:
        malformed.append(json.dumps({**gold,**pair}).encode())
    assert not any(grade(b) for b in malformed)
    print(json.dumps(dict(legal=len(all_answers),accepted=hits,malformed=len(malformed),false_accept=0)))
