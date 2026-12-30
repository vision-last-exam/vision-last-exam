"""The original observations were transcribed before scoring. Inspect the atlas and images separately.
Starting at each of the 576 recorded type positions, rebuild the forces and every reported kit cost.
Run from any folder, using python3 with NumPy and SciPy. Does not import the solver or grader.
"""
from pathlib import Path
import csv,json,itertools
import numpy as np
from scipy.spatial import cKDTree
HERE=Path(__file__).resolve().parent
TABLE=HERE.parents[1]/'index.csv'
LEDGER=HERE.parents[1]/'ledger.json'
def load(p):return json.loads(p.read_text())
rows=list(csv.DictReader(TABLE.open(encoding='utf-8')))
letters=[r['forms']for r in rows]
base=load(LEDGER)
weights=np.zeros(len(rows),int)
for ordinal,row in enumerate(rows):
    t,y,x=(int(row[k])-1 for k in ['tray','tray_row','tray_column'])
    part=base['entries'][288*t+16*y+x]
    assert part['old']+part['brush']==row['forms']
    assert int(row['column'])*20+70==part['x']
    assert (int(row['frame_zero_based'])//4+base['front'])%36==part['pocket']
    weights[ordinal]=part['rings']
orig=[(-base['front'])%36,(base['right_zero']-base['front'])%36]
assert orig==[1,18]
col=np.array([int(r['column'])for r in rows])
phase=np.array([np.pi*int(r['frame_zero_based'])/72 for r in rows])
frac=(70+20*col)/480
ux,uy=np.cos(phase),np.sin(phase)
F=np.column_stack([ux*(1-frac),uy*(1-frac),ux*frac,uy*frac])
angles=np.repeat(np.arange(36),50)*np.pi/18
grams=np.tile(np.arange(2,101,2),36)
def end(z,k):
    a=angles+z*np.pi/18
    f=np.r_['0,2',np.zeros((1,2)),np.c_[grams*np.cos(a),grams*np.sin(a)]]
    return np.c_[f*k,f*(1-k)]
grid=-(end(1,.875)[:,None,:]+end(18,.125)[None,:,:]).reshape(-1,4)
assert grid.shape==(3243601,4)
def kit(i):
    return [[(n-1)//50,2*((n-1)%50+1)] if n else [0,0]for n in divmod(int(i),1801)]
def ident(setting):
    left,right=[50*slot+w//2 for slot,w in setting]
    assert setting==kit(left*1801+right)
    return left*1801+right
clean=weights@F
objective=np.square(grid-clean).sum(1)
truebest=int(objective.argmin())
assert kit(truebest)==[[6,16],[28,14]]
second=np.partition(objective,1)[1]
assert .97096 < objective[truebest] < .97097 < 1.51559 < second < 1.51560
print('Best and runner up',objective[truebest],second)
tree=cKDTree(grid)
for path in sorted(HERE.glob('*-error-map.json')):
    trial=load(path)
    at=ident(trial['submitted'])
    wood=np.array(trial['wood'],int)-1
    tray=np.array(trial['paper'],int)-1
    n=np.arange(len(weights))
    assert np.array_equal(np.sort(wood),n) and np.array_equal(np.sort(tray),n)
    dest=np.argsort(tray)[wood]
    print(path.name,'reads wrong',sum(wood!=n),sum(tray!=n),'joins wrong',sum(dest!=n),'mass errors',sum(weights[dest]!=weights))
    print('Cost on the released mechanism, rank',objective[at],1+sum(objective<objective[at]-1e-8))
    predicted=weights[dest]@F
    optimum=int(tree.query(predicted)[1])
    print('On the observed matching with measured masses',kit(optimum))
    if trial['name']!='first':continue
    assert optimum==at
    seen=set();deltas=[];allgroups=[]
    for j in n:
        if j in seen or dest[j]==j:continue
        g=[];k=j
        while k not in seen:
            g.append(k);seen.add(k);k=dest[k]
        assert k==j
        allgroups.append(''.join(letters[r][1]for r in g))
        if np.any(weights[dest[g]]!=weights[g]):
            deltas.append((weights[dest[g]]-weights[g])@F[g])
    assert len(allgroups)==13 and len(deltas)==11
    choices=np.array(list(itertools.product((0,1),repeat=len(deltas))))
    every=clean+choices@np.array(deltas)
    values,ids=tree.query(every,2)
    assert (values[:,1]>values[:,0]+1e-8).all()
    hits=ids[:,0]==truebest
    assert hits.sum()==5 and min((1-choices[hits]).sum(1))==4
    print('Whole-cycle combinations',len(every),'reproducing optimum',sum(hits),'fewest corrections',min((1-choices[hits]).sum(1)))
    other=ident([[7,14],[27,18]])
    diff=lambda x:np.square(grid[at]-x).sum(-1)-np.square(grid[other]-x).sum(-1)
    assert diff(clean)>14.87
    # The difference is affine, so the worst adjustments can be combined exactly.
    fixed=['阁阔阉','颂颁','领颔额']
    names=[s for s in allgroups if s not in fixed]+['触觞','镐镝']
    assert len(set(''.join(names)))==sum(map(len,names))
    possible=np.zeros((1,4))
    for s in names:
        ix=[next(i for i,k in enumerate(letters)if k[1]==c)for c in s]
        args=np.array(list(itertools.permutations(ix)))
        alternatives=(weights[args]-weights[ix])@F[ix]
        possible=(possible[:,None,:]+alternatives[None,:,:]).reshape(-1,4)
    margins=diff(clean+possible)
    assert len(possible)==12288 and margins.min()>2.9025
    print('Alternative left pocket 7, minimum advantage',margins.min(),'configurations',len(possible))
# Supplemental diagnostic on second-attempt errors. This uses the same full kit grid.
q=load(HERE/'second-error-map.json')
wood,tray=(np.asarray(q[k])-1 for k in ('wood','paper'))
dest=np.argsort(tray)[wood]
seen=set();active=[]
for j in n:
    if j in seen or dest[j]==j:continue
    part=[];k=j
    while k not in seen:
        part.append(k);seen.add(k);k=dest[k]
    if np.any(weights[dest[part]]!=weights[part]):
        active.append((weights[dest[part]]-weights[part])@F[part])
assert len(active)==21
right=0;minimum=len(active)
for low in range(0,1<<21,32768):
    m=np.arange(low,low+32768,dtype=np.uint32)
    states=(m[:,None]>>np.arange(21,dtype=np.uint32))&1
    dist,ids=tree.query(clean+states@np.array(active),2)
    assert np.min(dist[:,1]**2-dist[:,0]**2)>1e-9
    keep=ids[:,0]==truebest
    right+=int(keep.sum())
    if keep.any():minimum=min(minimum,21-int(states[keep].sum(1).max()))
print('Second: whole-cycle mixtures, recovered and fewest corrections',1<<21,right,minimum)
assert right==6160 and minimum==5

# Reading stress sets. Do not infer that every permutation is consistent with the imagery.
ids=[ident(load(HERE/(k+'-error-map.json'))['submitted']) for k in ('first','second')]
for groups in [['视讽','乌鸟','额颤','阁阉','触觞'],['视讽殒','乌鸟','额颤','阁阉','触觞','镐镝','觅觉']]:
    possible=clean[None,:]
    names=['']
    for group in groups:
        ix=[next(i for i,k in enumerate(letters)if k[1]==c)for c in group]
        possibilities=list(itertools.permutations(ix))
        step=(weights[possibilities]-weights[ix])@F[ix]
        possible=(possible[:,None,:]+step[None,:,:]).reshape(-1,4)
        names=[(text+' '+''.join(letters[j][1] for j in opt)).strip()for text in names for opt in possibilities]
    d,ix=tree.query(possible,2)
    assert np.all(d[:,0]<d[:,1]-1e-9)
    winners=ix[:,0]
    hits=[int((winners==i).sum())for i in ids]
    print('Sensitivity inventory',len(winners),'unique optimal kits',len(set(winners)),'matches',hits)
    if len(winners)==32:
        assert hits==[0,0] and len(set(winners))==18
    else:
        assert len(winners)==384 and hits==[0,8] and len(set(winners))==40
        # Every one of the eight cases reverses the two bird weights and assigns the 6-ring label to 殒.
        assert all(names[j].split()[1]=='鸟乌' and names[j].split()[0][-1]=='讽'for j in np.flatnonzero(winners==ids[1]))

