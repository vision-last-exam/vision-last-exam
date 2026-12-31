"""All unequal-value swaps and single-value replacements, no task retuning."""
from recover import HERE, Q, PROMPT, solve, LOG, LANES, END, START, transitions
from collections import Counter
from itertools import combinations
import json

def analyze(ref):
    codes=[int(s.split()[-1]) for s in PROMPT.split('Key (panel')[1].split('\n\n')[1].splitlines()]
    gold=solve(ref)['gaps']
    hist=Counter()
    examples={}
    def assess(changed,label,op):
        rec=solve(changed)
        if not rec:
            outcome='impossible'
        else:
            diff=[i+1 for i,(a,b) in enumerate(zip(gold,rec['gaps'])) if a!=b]
            outcome='same' if not diff else 'changed'
            examples.setdefault(label+'_'+outcome,dict(edit=op,affected=diff))
        hist[label+'_'+outcome]+=1
        return outcome
    for i,j in combinations(range(len(ref)),2):
        if ref[i]!=ref[j]:
            x=ref.copy()
            x[i],x[j]=x[j],x[i]
            assess(x,'between' if Q[i][0]!=Q[j][0] else 'within',[i+1,j+1])
    singles={}
    for i,a in enumerate(ref):
        row=Counter()
        for b in codes:
            if a!=b:
                x=ref.copy()
                x[i]=b
                row[assess(x,'one',[i+1,a,b])]+=1
        singles[i+1]=row
    return dict(histogram=hist,examples=examples,positions_sensitive=sum(r['changed']>0 for r in singles.values()),by_query=singles)

if __name__=='__main__':
    print(json.dumps(analyze(json.loads((HERE/'reference.json').read_text())['readings']),indent=2))
