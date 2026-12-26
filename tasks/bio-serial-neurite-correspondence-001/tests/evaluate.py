import argparse,json
from pathlib import Path
def evaluate(gt,pred):
    rows=[];error=None
    try:
        if not isinstance(pred,dict) or set(pred)!={'queries','relations'}:raise ValueError('Wrong root schema')
        for k in ('queries','relations'):
            if not isinstance(pred[k],dict) or set(pred[k])!=set(gt[k]):raise ValueError('Wrong '+k+' keys')
        for k,truth in gt['queries'].items():
            q=pred['queries'][k]
            if not isinstance(q,dict) or set(q)!={'start_id','end_id'} or any(type(q[i]) is not int for i in q):raise ValueError('Malformed ID row '+k)
            for side in ('start_id','end_id'):rows.append({'query':k,'field':side,'pass':q[side]==truth[side]})
        for k,truth in gt['relations'].items():
            q=pred['relations'][k]
            if type(q) is not bool:raise ValueError('Wrong relation type '+k)
            rows.append({'query':k,'field':'same_neurite','pass':q==truth})
    except (ValueError,KeyError,TypeError) as e:error=str(e)
    total=2*len(gt['queries'])+len(gt['relations']);passed=sum(r['pass'] for r in rows)
    return {'reward':int(error is None and passed==total),'passed_checks':passed,'total_checks':total,'error':error,'rows':rows}
def main():
    p=argparse.ArgumentParser()
    for k in ('gt','pred','reward','report'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args();gt=json.loads(a.gt.read_text())
    try:
        def pairs(items):
            d={}
            for k,v in items:
                if k in d:raise ValueError('duplicate JSON key')
                d[k]=v
            return d
        out=evaluate(gt,json.loads(a.pred.read_text(),object_pairs_hook=pairs))
    except (OSError,ValueError,TypeError) as e:out={'reward':0,'passed_checks':0,'total_checks':2*len(gt['queries'])+len(gt['relations']),'error':str(e)}
    a.reward.parent.mkdir(parents=True,exist_ok=True);a.report.parent.mkdir(parents=True,exist_ok=True)
    a.reward.write_text(str(out['reward'])+'\n');a.report.write_text(json.dumps(out,indent=2)+'\n');print(json.dumps({k:v for k,v in out.items() if k!='rows'}))
if __name__=='__main__':main()
