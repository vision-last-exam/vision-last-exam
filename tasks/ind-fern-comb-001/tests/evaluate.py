"""Strict grading of one signed installation."""
import json
import sys
from pathlib import Path

def unique(items):
    obj={}
    for k,v in items:
        if k in obj:
            raise ValueError
        obj[k]=v
    return obj

def reject(_):
    raise ValueError

def read(path):
    obj=json.loads(path.read_text(encoding='utf-8'),object_pairs_hook=unique,
                   parse_constant=reject,parse_float=reject)
    if type(obj) is not dict or set(obj)!={'strips'}:
        raise ValueError
    a=obj['strips']
    if type(a) is not list or len(a)!=8 or any(type(v) is not int for v in a):
        raise ValueError
    if sorted(map(abs,a))!=list(range(1,9)):
        raise ValueError
    return a

def main(root,out):
    gt=read(Path(__file__).with_name('gt.json'))
    reward,reason=0,'missing or invalid response'
    try:
        answer=read(root/'answer.json')
        reward=int(answer==gt)
        reason='exact installation' if reward else 'installation differs'
    except Exception:
        pass
    out.mkdir(parents=True,exist_ok=True)
    (out/'reward.txt').write_text(str(reward)+'\n')
    (out/'report.json').write_text(json.dumps(dict(reward=reward,reason=reason))+'\n')

if __name__=='__main__':
    main(Path(sys.argv[1]),Path(sys.argv[2]))
