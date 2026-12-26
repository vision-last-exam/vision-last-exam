"""Offline binary verifier. Decimal comparisons include both tolerance endpoints."""
import argparse
from decimal import Decimal
import json
from pathlib import Path
import stat

HEIGHT_TOLERANCE_MM = Decimal('1.00')

def unique(pairs):
    result={}
    for k,v in pairs:
        if k in result:
            raise ValueError('duplicate key')
        result[k]=v
    return result

def invalid(token):
    raise ValueError('invalid number')

def read_answer(path):
    info=path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_size>16384:
        raise ValueError('expected a regular file, at most 16 KiB')
    return json.loads(path.read_text(encoding='utf-8'),object_pairs_hook=unique,
                      parse_float=Decimal,parse_constant=invalid)

def grade(gt,pred):
    if type(pred) is not dict or set(pred)!=set(gt):
        raise ValueError('expected exactly the four required keys')
    for key,lo,hi in [('frame',0,5),('highest_point',1,8),('lowest_point',1,8)]:
        v=pred[key]
        if type(v) is not int or not lo<=v<=hi:
            raise ValueError('invalid '+key)
    if pred['highest_point']==pred['lowest_point']:
        raise ValueError('identical station IDs')
    value=pred['height_difference_mm']
    if type(value) not in (int,Decimal) or value<0:
        raise ValueError('invalid height_difference_mm')
    goal=gt['height_difference_mm']
    dt=abs(pred['frame']-gt['frame'])
    checks={'frame':dt==0,'highest_point':pred['highest_point']==gt['highest_point'],
            'lowest_point':pred['lowest_point']==gt['lowest_point'],
            'height_difference_mm':goal-HEIGHT_TOLERANCE_MM<=value<=goal+HEIGHT_TOLERANCE_MM}
    return dict(reward=int(all(checks.values())),checks=checks,frame_error=dt,
                absolute_error_mm=str(abs(Decimal(value)-goal)) if value<10**12 else '>1e11')

def main():
    p=argparse.ArgumentParser()
    for key in ('gt','pred','reward','report'):
        p.add_argument('--'+key,type=Path,required=True)
    args=p.parse_args()
    gt=read_answer(args.gt)
    try:
        report=grade(gt,read_answer(args.pred))
    except (OSError,ValueError,ArithmeticError,RecursionError) as e:
        report={'reward':0,'error':str(e)[:180]}
    args.report.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    args.reward.write_text(str(report['reward'])+'\n',encoding='ascii')
    print(json.dumps(report))
if __name__=='__main__': main()
