from pathlib import Path
import json,sys,itertools
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'solution'))
from solve import states,sticks,rack,tiles,solve
result={}
for weight,name in enumerate(sorted(set(d['seal'] for d in states.values())),1):
 a,b,c=[d for d in states.values() if d['seal']==name]
 pair=sticks(a)[0]
 address=[ord(l)-64 for l in pair]
 near,r,y=rack(b);depths=[int(r[2]),int(y[2])]
 chains=tiles(c)
 def strip(q):return ''.join(q[k] for k,n in enumerate(c['pattern']) if n is None and k not in address)
 def matches(vals):return [q for q in chains if all(int(q[k])==n for k,n in zip(address,vals) if n!=None)]
 right,=matches(depths);wrong,=matches([5-n for n in depths])
 result[name]=dict(weight=weight,columns=[d['column'] for d in (a,b,c)],repair=pair,addresses=address,near=near,red=r,yellow=y,depths=depths,chains=len(chains),red_only=len(matches([depths[0],None])),yellow_only=len(matches([None,depths[1]])),chain=right,strip=strip(right),inverted_strip=strip(wrong))
codes=set()
for v in itertools.product(['strip','inverted_strip'],repeat=3):
 codes.add(''.join(str(sum(int(q)*j for j,q in enumerate(col,1))%7) for col in zip(*(d[x] for d,x in zip(result.values(),v)))))
assert len(codes)==8
assert solve()==json.loads((root/'tests/gt.json').read_text())['code']
(root/'authoring/certificate.json').write_text(json.dumps(result,indent=2))
print(result)
