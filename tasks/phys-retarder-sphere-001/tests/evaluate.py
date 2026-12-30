"""Validate one unordered set of physical clutch numbers."""
import json
import sys
from pathlib import Path

def reject(_):
    raise ValueError('invalid number')

def unique(items):
    if len(dict(items))!=len(items):
        raise ValueError('duplicate key')
    return dict(items)

def read(path):
    obj=json.loads(path.read_text(encoding='utf-8'),parse_constant=reject,
                   object_pairs_hook=unique)
    if type(obj) is not dict or set(obj)!={'stalled'}:
        raise ValueError('schema')
    a=obj['stalled']
    if type(a) is not list or len(a)!=3 or any(type(i) is not int or not 1<=i<=12 for i in a):
        raise ValueError('triple')
    if len(set(a))!=3:
        raise ValueError('distinct')
    return set(a)

def main(workspace,logs):
    logs.mkdir(parents=True,exist_ok=True)
    expected=read(Path(__file__).with_name('gt.json'))
    try:
        reported=read(workspace/'answer.json')
    except (OSError,ValueError,OverflowError,RecursionError):
        reported=None
    reward=int(reported==expected)
    (logs/'reward.txt').write_text(f'{reward}\n')
    (logs/'report.json').write_text(json.dumps({'reward':reward,'valid':reported is not None})+'\n')

if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
