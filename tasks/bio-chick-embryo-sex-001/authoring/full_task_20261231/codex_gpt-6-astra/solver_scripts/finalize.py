import json,itertools,numpy as np
from scipy.special import softmax
specs=[
 ('transductive_results.json',['0.1_0.3','0.1_1','0.3_0.3','0.3_1']),
 ('transductive_raw.json',['0.3_0.3','0.3_1','1_0.3','1_1']),
 ('transductive_shape.json',['0.1_0.3','0.1_1','0.3_0.3','0.3_1'])]
family_scores=[];family_summary={}
for fn,keys in specs:
 d=json.load(open(fn));signs=np.array(d['signs']);records=d['records'];assert len(records)==16
 scores=[]
 for key in keys:
  s=np.array([r[key]['score'] for r in records]);s-=s.mean(1,keepdims=True)
  scale=np.median(s[:-1].std(1));scores.append(s/scale)
 score=np.mean(scores,axis=0);family_scores.append(score)
 pred=signs[np.argmax(score,axis=1)]
 family_summary[fn]={'heldout_pair_accuracy':float((pred[:-1]==1).mean()),'heldout_all_five_accuracy':float(np.all(pred[:-1]==1,axis=1).mean()),'query_female':['A' if p==1 else 'B' for p in pred[-1]]}
combined=np.mean(family_scores,axis=0);prediction=signs[np.argmax(combined,axis=1)]
answer={'female_cohort':{f'pair_{i+1}':('A' if s==1 else 'B') for i,s in enumerate(prediction[-1])}}
report={'families':family_summary,'ensemble_heldout_pair_accuracy':float((prediction[:-1]==1).mean()),'ensemble_heldout_all_five_accuracy':float(np.all(prediction[:-1]==1,axis=1).mean()),'answer':answer}
json.dump(report,open('validation_report.json','w'),indent=2)
with open('answer.json','w') as f:json.dump(answer,f,separators=(',',':'));f.write('\n')
raw=open('answer.json','rb').read();assert len(raw)<8192
parsed=json.loads(raw);assert set(parsed)=={'female_cohort'}
assert set(parsed['female_cohort'])=={f'pair_{i}' for i in range(1,6)}
assert all(v in ['A','B'] for v in parsed['female_cohort'].values())
print(json.dumps(report,indent=2))
print('Validated answer.json:',raw.decode().strip())
