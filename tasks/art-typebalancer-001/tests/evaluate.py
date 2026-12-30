"""Closed, exact comparison with the independently recorded optimum."""
import json
import os
from pathlib import Path

def reject(*_):
    raise ValueError

def unique(pairs):
    obj=dict(pairs)
    if len(obj)!=len(pairs):
        reject()
    return obj

def grade(path):
    target=json.loads(Path(__file__).with_name('gt.json').read_text())
    try:
        obj=json.loads(path.read_text('utf-8'),object_pairs_hook=unique,
                       parse_constant=reject,parse_float=reject)
        if type(obj)!=dict or set(obj)!=set(target):
            reject()
        for a in obj.values():
            if type(a)!=list or len(a)!=2 or not all(type(x)==int for x in a):
                reject()
            i,m=a
            if not (0<=i<36 and 0<=m<=100 and m%2==0 and (m or i==0)):
                reject()
        return int(obj==target),obj
    except Exception:
        return 0,None

if __name__=='__main__':
    folder=Path(os.environ.get('VLE_LOG_DIR','/logs/verifier'))
    folder.mkdir(exist_ok=True,parents=True)
    reward,ans=grade(Path(os.environ.get('VLE_WORKSPACE_DIR','/workspace'))/'answer.json')
    (folder/'report.json').write_text(json.dumps(dict(reward=reward,valid=ans is not None))+'\n')
    (folder/'reward.txt').write_text(str(reward)+'\n')
