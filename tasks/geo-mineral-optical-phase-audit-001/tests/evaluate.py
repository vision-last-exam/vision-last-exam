#!/usr/bin/env python3
import argparse,json
from pathlib import Path

def distinct_pairs(ps):
    out={}
    for k,v in ps:
        if k in out: raise ValueError(f'duplicate key {k}')
        out[k]=v
    return out
def invalid_constant(s): raise ValueError(f'invalid number {s}')
def grade(gt,pred):
    g=json.loads(Path(gt).read_text(),object_pairs_hook=distinct_pairs,parse_constant=invalid_constant)
    try:
        p=json.loads(Path(pred).read_text(),object_pairs_hook=distinct_pairs,parse_constant=invalid_constant)
        if not isinstance(p,dict): raise ValueError('expected object')
        valid_shape=set(p)==set(g) and all(isinstance(x,str) for x in p.values())
        matched=sum(p.get(k)==v for k,v in g.items())
        return {'reward':int(valid_shape and matched==len(g)), 'matched':matched,'total':len(g),'valid_schema':valid_shape}
    except (OSError,ValueError,TypeError):
        return {'reward':0,'matched':0,'total':len(g),'valid_schema':False}
if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('--gt',required=True);a.add_argument('--pred',required=True);a.add_argument('--reward');a.add_argument('--report')
    q=a.parse_args(); r=grade(q.gt,q.pred);print(json.dumps(r))
    if q.reward:Path(q.reward).write_text(str(r['reward']))
    if q.report:Path(q.report).write_text(json.dumps(r))
