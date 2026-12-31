"""Find the minimum number of provisional readings that surviving records contradict."""
from recover import Q, HERE, LOG, LANES, END
from itertools import product
from collections import Counter
from math import prod
from pathlib import Path
import json,sys

def minimum(values):
    dims=[n+1 for n in END]
    strides=[prod(dims[j+1:])for j in range(4)]
    costs=bytearray(prod(dims))
    for idx,state in enumerate(product(*map(range,dims))):
        if not idx:
            continue
        value=LOG[sum(state)-1]
        costs[idx]=min(costs[idx-strides[j]]+int(bool(value) and values[LANES[j][n-1]]!=value)
                       for j,n in enumerate(state) if n)
    possible=[set()for _ in Q]
    paths={END:1}
    for value in reversed(LOG):
        next_paths=Counter()
        for state,num in paths.items():
            idx=sum(s*n for s,n in zip(strides,state))
            for j,n in enumerate(state):
                if not n:
                    continue
                q=LANES[j][n-1]
                proposed=value or values[q]
                if costs[idx-strides[j]]+(values[q]!=proposed)==costs[idx]:
                    possible[q].add(proposed)
                    nxt=state[:j]+(n-1,)+state[j+1:]
                    next_paths[nxt]+=num
        paths=next_paths
    ref=json.loads((HERE/'reference.json').read_text())['readings']
    return dict(minimum_edits=costs[-1],paths=sum(paths.values()),
                forced_edits=[i+1 for i,v in enumerate(possible) if values[i] not in v],
                not_correctable_by_minimum_edits=[i+1 for i,v in enumerate(possible) if ref[i] not in v],
                provisional_errors=[i+1 for i in range(len(ref)) if ref[i]!=values[i]])
if __name__=='__main__':
    data=json.loads(Path(sys.argv[1]).read_text())
    print(json.dumps(minimum(data if isinstance(data,list)else data['readings'])))
