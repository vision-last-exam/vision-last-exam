import json, math, os, re, hashlib
root='/home/hshen14/claude_outbox/2026-12-27_sexing_vle_feasibility/blind_parent_independent'
gt=json.load(open(root+'/gt.json'))['queries']
raw=open('/home/hshen14/claude_outbox/dsh_20261227-072126_1060010/cc_run_output.txt').read().strip()
m=re.search(r'\{.*\}', raw, re.S)
pred=json.loads(m.group(0))
ok=sum(1 for k in gt if pred.get(k)==('female' if gt[k]==1 else 'male'))
female_recall=sum(1 for k in gt if gt[k]==1 and pred.get(k)=='female')/sum(1 for k in gt if gt[k]==1)
male_recall=sum(1 for k in gt if gt[k]==0 and pred.get(k)=='male')/sum(1 for k in gt if gt[k]==0)
p_two_sided=2*sum(math.comb(12,k) for k in range(6,13) if k>=6)*0.5**12
# exact two-sided binomial: sum over k with P(k)<=P(6)
probs=[math.comb(12,k)*0.5**12 for k in range(13)]
p_exact=sum(p for k,p in enumerate(probs) if p<=probs[6]+1e-15)
res={'probe':'parent independent blind probe, HH19 512px heart-crop, 4 refs (2F/2M) + 12 queries (6F/6M)',
 'solver':'claude CLI on siai-0 account pc, default model, fresh session, tools=Read only',
 'answer_path':'/home/hshen14/claude_outbox/dsh_20261227-072126_1060010/cc_run_output.txt',
 'prereg_sha256':'23e5ffcacc67a4b781166219d0e095206b340e3ec74e5f4aa6896c43687dab46',
 'correct':ok,'n':12,'accuracy':ok/12,'reward':int(ok==12),
 'female_recall':female_recall,'male_recall':male_recall,
 'majority_class_baseline_accuracy':0.5,'binomial_two_sided_p_vs_0.5':p_exact,
 'random_guess_all12_probability':0.5**12,
 'predictions':pred,'truth_male_female':{'q%02d'%i:('female' if gt['q%02d'%i]==1 else 'male') for i in range(1,13)}}
json.dump(res,open(root+'/RESULT.json','w'),indent=1)
print(json.dumps(res,indent=1))
