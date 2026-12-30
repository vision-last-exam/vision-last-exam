"""A concrete competing repair in the observed panel coordinates."""
import sys,json
from pathlib import Path
from audit import joins,rebuild,cuff,table,np
root=Path(sys.argv[1])
pp,centers=rebuild.evidence(json.loads((root/'log.json').read_text()))
valid=cuff.matches(table,pp)
plans,n=cuff.solve(valid,np.array([k is None for k in pp]))
p,=plans
answer=cuff.cord(p,centers)
rivals=[]
for i in range(12,84):
    for k in (1,2,3):
        q=p.copy()
        q[i]=(q[i]//4)*4+(q[i]+k)%4
        failures=[(a,b) for a,b in joins(q) if not valid[a,b]]
        other=cuff.cord(q,centers)
        if other!=answer:
            rivals.append((len(failures),i,k,p[i]//4,p[i]%4,failures,other))
print('different output single inner turns',len(rivals))
print('best such rival',min(rivals))
