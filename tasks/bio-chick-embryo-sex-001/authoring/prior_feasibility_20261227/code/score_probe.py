import json,sys
from scipy.stats import binomtest
key=json.load(open('blind/key_private/probe_key.json'))
for run in sys.argv[1:]:
    t=open(run).read(); s=t[t.find('{'):t.rfind('}')+1]
    try: ans=json.loads(s)['answers']
    except Exception: ans=json.loads(json.loads(t)['result'])['answers']
    q=[k for k in key if k.startswith('Q')]
    c=sum(str(ans.get(k,'')).strip().lower()==key[k][0] for k in q)
    nf=sum(str(ans.get(k,'')).strip().lower()=='female' for k in q)
    print(run, f'{c}/16', 'pred_female', nf, 'binom p', round(binomtest(c,16,0.5,alternative='greater').pvalue,3), 'reward', int(c>=14))
