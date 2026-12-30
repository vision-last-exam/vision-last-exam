"""Offline whist collation. Run in the directory of the supplied PNGs."""
import json, sys
from itertools import product
from collections import Counter, defaultdict
from pathlib import Path
import cv2, numpy as np
def readpacket(label):
  img=cv2.imread(label+'.png',0)
  assert img.shape[1]==704 and img.shape[0]%872==0
  return (255-img).reshape(-1,872,704)
def extract_card(tile, seat):
  x,y=[(352,171),(553,436),(352,701),(146,436)][seat]
  edges=[]
  for t,mid,c,r,w in [(tile.T,x,y,132,89),(tile,y,x,90,130)]:
    profile=t[:,c-r+10:c+r-10].mean(1)
    profile=np.convolve(profile,np.ones(5)/5,'same')
    a,b=mid-w,mid+w
    radius=39 if w==89 else 14
    candidates=np.arange(max(0,a-radius),min(a+radius+1,len(profile)-w*2-7))
    pairs=candidates[:,None]+np.arange(w*2-7,w*2+8)
    scores=profile[candidates,None]+profile[pairs]-np.abs(candidates[:,None]-a)*0.5-np.abs(pairs-b)*0.5-2*np.abs(pairs-candidates[:,None]-w*2)
    i,j=np.unravel_index(scores.argmax(),scores.shape)
    edges.append((candidates[i],pairs[i,j],profile[candidates[i]],profile[pairs[i,j]]))
  (l,r,lv,rv),(u,d,uv,dv)=edges
  crop=tile[u:d,l:r]
  return cv2.resize(crop,(72,104),interpolation=cv2.INTER_AREA),[l,r,u,d,lv,rv,uv,dv]
def extract_all():
  ims=[]; meta=[]; labels=[]
  for lab in [f'k{i}{j}' for i in range(2) for j in range(4)]+[f'{c}{i:02}' for c in 'ABCDEFGH' for i in range(1,36)]:
    for t,tile in enumerate(readpacket(lab)):
      for seat in range(4):
        im,m=extract_card(tile,seat)
        ims.append(im);meta.append(m);labels.append(lab+str(t+1)+'NESW'[seat])
  X=np.stack(ims)
  M=np.array(meta)
  return X,labels

# Manual read of k00..k03 in NESW order. Each row is one trick.
opener='''CA C4 C2 CJ
DQ DA D8 D4
C7 C5 CT H2
S2 S4 SA SQ
HA H3 H6 H7
H5 H9 HQ HK
S5 SK S9 ST
D3 HJ HT H4
C9 C6 C8 D6
DK D2 D9 S3
D5 DJ DT S6
S7 C3 CK S8
D7 CQ H8 SJ'''.split()
ranks='23456789TJQKA'
assert set(opener)=={s+r for s in 'CDHS' for r in ranks}
# Visual transcription of R01..R35. The dealer text cycles East/South/West/North.
trumps=''.join('CCCC DCDS SDCS SSCC SCHD DSDD HHSH HSCD CCD'.split())
dealers='ESWN'*8+'ESW'
assert len(trumps)==len(dealers)==35

def recognize(X, labels):
    # Center and normalize blurred intensities inside the frame. Initialize with
    # 52 manually named templates, then average all examples of each identity.
    all_reads=[]
    for sigma in (0.5,1,1.8):
        V=np.stack([cv2.GaussianBlur(a,(11,11),sigma)[4:-4,4:-4].astype('f').ravel() for a in X])
        V-=V.mean(axis=1,keepdims=True)
        V/=np.linalg.norm(V,axis=1,keepdims=True)
        S=V@V[:52].T
        for _ in range(2):
            T=np.array([V[S.argmax(1)==j].mean(0) for j in range(52)])
            T/=np.linalg.norm(T,axis=1,keepdims=True)
            S=V@T.T
        all_reads.append(S.argmax(1))
        print('blur',sigma,'minimum correlation %.4f, minimum lead %.4f'%(S.max(1).min(),np.diff(np.sort(S,axis=1)[:,-2:],axis=1).min()))
    assert np.all(np.stack(all_reads)==all_reads[0])
    card=dict(zip(labels,[opener[j] for j in all_reads[0]]))
    for k,old,new in [('C113S','H5','S5'),('H292W','HA','CA'),('B074S','S4','C4')]:
        assert card[k]==old
        card[k]=new
    packets=defaultdict(list)
    for label in labels[::4]:
        packets[label[:3]].append(tuple(card[label[:4]+s] for s in 'NESW'))
    for group in ('ABCD','EFGH'):
        counts=Counter(c for label,c in card.items() if label[0] in group)
        assert counts==Counter({c:35 for c in opener})
    return packets

def concatenate(packets,keys):
    return [t for key in keys for t in packets[key]]

def reconstruct(packets,group):
    # Join disjoint packet pairs on complementary 52-bit deck masks.
    masks={}
    for key,tricks in packets.items():
        cards=sum(tricks,())
        assert len(cards)==len(set(cards))
        masks[key]=sum(1<<opener.index(c) for c in cards)
    def pairs(x,y):
        for i,j in product(range(1,36),repeat=2):
            a,b=f'{x}{i:02}',f'{y}{j:02}'
            if not (masks[a]&masks[b]):
                yield masks[a]|masks[b],(a,b)
    first=defaultdict(list)
    for m,ab in pairs(*group[:2]):
        first[m].append(ab)
    combos=[]
    for m,cd in pairs(*group[2:]):
        for ab in first.get(((1<<52)-1)^m,[]):
            combos.append(ab+cd)
    print(group,'complete-deck combinations',len(combos))
    assert len(combos)==35
    assert sorted(sum(combos,()))==sorted(k for k in packets if k[0] in group)
    return sorted(combos)

def signature(tricks):
    assert len(tricks)==13 and set(sum(tricks,()))==set(opener)
    return tuple(tuple(sorted(hand)) for hand in zip(*tricks))

def play(tricks,trump,dealer):
    leader=('NESW'.index(dealer)+1)%4
    captures=[]
    ns=0
    for n,t in enumerate(tricks):
        suit=t[leader][0]
        for i,c in enumerate(t):
            if c[0]!=suit:
                assert not any(later[i][0]==suit for later in tricks[n+1:])
        def strength(i):
            s,r=t[i]
            return (s==trump,s==suit,ranks.index(r))
        winner=max(range(4),key=strength)
        ns+=int(winner in (0,2))
        captures.append(t[winner])
        leader=winner
    return captures,ns

def solve():
    packets=recognize(*extract_all())
    ref=[concatenate(packets,[f'k{i}{j}' for j in range(4)]) for i in range(2)]
    assert signature(ref[0])==signature(ref[1])
    assert [play(t,'H','N')[1] for t in ref]==[7,6]
    table1=reconstruct(packets,'ABCD')
    table2=reconstruct(packets,'EFGH')
    by_hand={signature(concatenate(packets,keys)):keys for keys in table2}
    assert len(by_hand)==35
    boards=[]
    balance=1
    print('board trump dealer NS1 NS2 balance')
    for n,(keys1,trump,dealer) in enumerate(zip(table1,trumps,dealers),1):
        assert keys1[0]==f'A{n:02}'
        t1=concatenate(packets,keys1)
        keys2=by_hand.pop(signature(t1))
        t2=concatenate(packets,keys2)
        links=[[hand2.index(c)+1 for c in hand1] for hand1,hand2 in zip(zip(*t1),zip(*t2))]
        assert all(sorted(link)==list(range(1,14)) for link in links)
        p1,ns1=play(t1,trump,dealer)
        p2,ns2=play(t2,trump,dealer)
        balance+=ns1-ns2
        print(f'{n:02}      {trump}     {dealer}      {ns1:2}  {ns2:2}  {balance:+d}')
        nums=[int(k[1:]) for k in keys1[1:]+keys2]
        boards.append(dict(packets=nums,links=links,captures=[p1,p2],balance=balance))
    assert not by_hand and len(boards)==35
    assert all(sorted(x)==list(range(1,36)) for x in zip(*(b['packets'] for b in boards)))
    return {'boards':boards}

if __name__=='__main__':
    result=solve()
    encoded=json.dumps(result,separators=(',',':'))+'\n'
    assert len(encoded)<1048576 and json.loads(encoded)==result
    print('output bytes',len(encoded))
    if '--submit' in sys.argv:
        with open('answer.json','x',encoding='utf8') as f: f.write(encoded)
    elif Path('answer.json').exists():
        assert json.loads(Path('answer.json').read_text())==result
        print('reproduction confirmed')
