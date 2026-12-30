import json
import os
from pathlib import Path


def reject(*_):
    raise ValueError("invalid JSON value")


def unique(pairs):
    obj={}
    for key,val in pairs:
        if key in obj:
            reject()
        obj[key]=val
    return obj


def read(path):
    doc=json.loads(path.read_text(encoding='utf-8'),object_pairs_hook=unique,
                   parse_float=reject,parse_constant=reject)
    if type(doc) is not dict or set(doc)!={'settings'}:
        reject()
    a=doc['settings']
    if type(a) is not list or len(a)!=4:
        reject()
    for pair in a:
        if type(pair) is not list or len(pair)!=2 or any(type(n) is not int for n in pair):
            reject()
        if not 0<=pair[0]<=23 or pair[1] not in (-1,1):
            reject()
    return a


if __name__=='__main__':
    truth=read(Path(__file__).with_name('gt.json'))
    out=Path(os.environ.get('VLE_LOG_DIR','/logs/verifier'))
    out.mkdir(exist_ok=True,parents=True)
    try:
        settings=read(Path(os.environ.get('VLE_WORKSPACE_DIR','/workspace'))/'answer.json')
        result=int(settings==truth)
        status='correct' if result else 'incorrect'
    except Exception:
        result,status=0,'missing or malformed'
    (out/'report.json').write_text(json.dumps({'reward':result,'status':status})+'\n')
    (out/'reward.txt').write_text(str(result)+'\n')
