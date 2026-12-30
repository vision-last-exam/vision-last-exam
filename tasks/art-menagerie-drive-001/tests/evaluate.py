"""Read one strictly typed JSON object without accepting duplicate keys."""
from pathlib import Path
import os,json

def object_only(pairs):
    o={}
    for k,v in pairs:
        if k in o:
            raise ValueError('duplicate key')
        o[k]=v
    return o

def reject(_):
    raise ValueError('non-integer')

def load(path):
    o=json.loads(Path(path).read_text(encoding='utf8'),parse_float=reject,
        parse_constant=reject,object_pairs_hook=object_only)
    if type(o)!=dict or set(o)!={'peak','strokes'}:raise ValueError
    p,s=o['peak'],o['strokes']
    if type(p)!=int or p<0 or type(s)!=list or not 1<=len(s)<=8:raise ValueError
    if not all(type(i)==int and 1<=i<=8 for i in s) or len(set(s))!=len(s):raise ValueError
    return p,sorted(s)

if __name__=='__main__':
    log=Path(os.getenv('VLE_LOG_DIR','/logs/verifier'))
    workspace=Path(os.getenv('VLE_WORKSPACE_DIR','/workspace'))
    log.mkdir(parents=True,exist_ok=True)
    expected=load(Path(__file__).with_name('gt.json'))
    try:
        ok=load(workspace/'answer.json')==expected
    except (OSError,ValueError,OverflowError,RecursionError,TypeError):
        ok=False
    (log/'report.json').write_text(json.dumps({'correct':ok})+'\n')
    (log/'reward.txt').write_text(str(int(ok))+'\n')
