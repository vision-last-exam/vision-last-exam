from render import *
def gen(seed,slots):
 r=random.Random(seed)
 for rep in range(4000):
  a=[r.randrange(7)];remaining=deck.copy()
  for k in range(16):
   choices=[j for j in range(7) if tile(j,a[-1]) in remaining]
   if not choices:break
   j=r.choice(choices);remaining.remove(tile(j,a[-1]));a.append(j)
  if len(a)!=17:continue
  ob=sorted(list(slots)+r.sample([i for i in range(1,16) if i not in slots],8))
  pat=[v if i not in ob else None for i,v in enumerate(a)]
  valid=list(paths(pat,remaining))
  if len(valid)<10 or len(valid)>240:continue
  def values(c):return tuple(c[i] for i in slots)
  from collections import Counter
  ct=Counter(map(values,valid))
  payload=lambda c:tuple(c[i] for i in ob if i not in slots)
  for c in valid:
   v=values(c)
   if ct[v]!=1 or not all(1<=n<=4 for n in v) or v[0]==v[1]:continue
   alt=tuple(5-n for n in v)
   if ct[alt]!=1 or not any(values(z)==alt and payload(z)!=payload(c) for z in valid):continue
   if any(len({payload(z) for z in valid if values(z)[k]==v[k]})<2 for k in range(2)):continue
   print(seed,rep,slots,v,ct[alt],len(valid),pat,c,flush=True)
   rack=sorted(remaining);r.shuffle(rack)
   return dict(pattern=pat,rack=rack,values=v,slots=slots,chain=c)
 raise RuntimeError
if __name__=='__main__':
 results=[gen(j,p) for j,p in enumerate([(2,6),(8,6),(2,7)])]
 Path('selected.json').write_text(json.dumps(results))
