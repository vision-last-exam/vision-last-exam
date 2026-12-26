import copy,json,importlib.util
from pathlib import Path
T=Path(__file__).resolve().parents[2];s=importlib.util.spec_from_file_location('g',T/'tests/evaluate.py');g=importlib.util.module_from_spec(s);s.loader.exec_module(g)
gt=json.loads((T/'tests/gt.json').read_text());key=next(iter(gt['queries']));rel=next(iter(gt['relations']))
def p():return copy.deepcopy(gt)
def score(x):return g.evaluate(gt,x)['reward']
out={'exact_expert_labels':score(p())}
x=p();x['queries'][key]['start_id']+=1;out['wrong_start']=score(x)
x=p();x['queries'][key]['end_id']+=1;out['wrong_end']=score(x)
x=p();x['relations'][rel]=not x['relations'][rel];out['wrong_relation']=score(x)
x=p();x['queries'][key]['start_id'],x['queries'][key]['end_id']=x['queries'][key]['end_id'],x['queries'][key]['start_id'];out['swapped_anchor']=score(x)
x=p();x['queries'][key]['start_id']=True;out['wrong_type']=score(x)
x=p();del x['queries'][key];out['missing_query']=score(x)
x=p();del x['relations'][rel];out['missing_relation']=score(x)
x=p();x['relations']={k:True for k in x['relations']};out['all_same']=score(x)
x=p();x['relations']={k:False for k in x['relations']};out['all_different']=score(x)
out['empty']=score({})
assert out['exact_expert_labels']==1 and all(v==0 for k,v in out.items() if k!='exact_expert_labels')
(T/'authoring/validation/controls.json').write_text(json.dumps(out,indent=2)+'\n');print(out)
