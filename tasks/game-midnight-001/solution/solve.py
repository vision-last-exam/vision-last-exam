from pathlib import Path
import json,itertools
states=json.loads(Path(__file__).with_name('states.json').read_text())
def sticks(d):
 valid=[]
 for edge in d['edges']:
  corrected=[v if v!=edge else v[::-1] for v in d['edges']]
  remaining=set('ABCDEFGHIJ');seq=''
  while remaining:
   free=sorted(remaining-{j for i,j in corrected if i in remaining})
   if not free:break
   if not seq:start=''.join(free)
   seq+=free[0];remaining.remove(free[0])
  if len(seq)==10:valid.append([edge[::-1],start,seq])
 assert len(valid)==1
 return valid[0]
def rack(d):
 board={tuple(map(int,k)):v for k,v in d['locations'].items()}
 result=['LU'[d['near']//3]]
 for col in 'RY':
  wins=set()
  for a in itertools.product(range(4),repeat=3):
   if a in board:continue
   for v in itertools.product(range(-1,2),repeat=3):
    if not any(v):continue
    for start in range(-3,1):
     if all(board.get(tuple(x+j*y for x,y in zip(a,v)))==col for j in range(start,start+4) if j):
      wins.add('%d%d%d'%(a[0]+1,a[1]+1,abs(a[2]-d['near'])+1))
  result.append(' '.join(sorted(wins)))
 return result
def tiles(d):
 avail=set(itertools.combinations_with_replacement(range(7),2))-set(map(tuple,d['rack']))
 chains=[]
 def walk(i,prev,tiles,s):
  if not tiles:chains.append(s);return
  for x,y in tiles:
   if prev not in (x,y):continue
   nxt=x+y-prev
   if d['pattern'][i] in (None,nxt):walk(i+1,nxt,tiles-{(x,y)},s+str(nxt))
 walk(1,d['pattern'][0],avail,str(d['pattern'][0]))
 return chains
def solve():
 strips=[]
 for seal in sorted(set(d['seal'] for d in states.values())):
  a,b,c=[d for d in states.values() if d['seal']==seal]
  addr=[ord(l)-64 for l in sticks(a)[0]]
  front,r,y=rack(b)
  assert len(r)==len(y)==3
  target=[int(r[2]),int(y[2])]
  assert all(c['pattern'][k]==None for k in addr)
  choices=tiles(c)
  def strip(chain):return [int(chain[i]) for i,v in enumerate(c['pattern']) if v==None and i not in addr]
  def matches(q,t):return [chain for chain in choices if all(int(chain[i])==v for i,v in zip(q,t))]
  correct,=matches(addr,target)
  flipped,=matches(addr,[5-v for v in target])
  assert strip(correct)!=strip(flipped)
  for i,v in zip(addr,target):assert len(set(tuple(strip(x)) for x in matches([i],[v])))>1
  strips.append(strip(correct))
 return ''.join(str((a+2*b+3*c)%7) for a,b,c in zip(*strips))
if __name__=='__main__':Path('answer.json').write_text(json.dumps({'code':solve()}))
