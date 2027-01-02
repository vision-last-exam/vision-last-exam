import os, json, glob, re, sys
from pathlib import Path
B='/home/antares/sexing_vle_sprint'; T=B+'/packet/tasks/bio-chick-embryo-sex-001'; A=T+'/environment/assets'
meta=__import__('numpy').load(B+'/prep/meta.npz',allow_pickle=True)
egg=meta['egg'].astype(int); y=meta['y'].astype(int); stage=meta['stage'].astype(str); sub=meta['sub'].astype(str)
mp=json.load(open(T+'/authoring/private_mapping.json'))['egg_to_anon']
mp={int(k):v for k,v in mp.items()}
print('meta rows',len(egg),'eggs',len(set(egg.tolist())),'F',int(y.sum()),'stages',{s:int((stage==s).sum()) for s in set(stage.tolist())})
imgs=[p for p in Path(A).rglob('*') if p.is_file()]
jpg=[p for p in imgs if p.suffix=='.jpg']; other=[p for p in imgs if p.suffix!='.jpg']
total=sum(p.stat().st_size for p in imgs)
print('asset files',len(imgs),'jpeg',len(jpg),'other',[p.name for p in other],'bytes',total,'MiB',round(total/1048576,3))
# labels
lab={}
for line in open(A+'/reference/labels.csv').read().splitlines()[1:]:
    k,v=line.split(','); lab[k]=v
print('label rows',len(lab),'female',sum(v=='female' for v in lab.values()))
assert len(lab)==951
# expected files and query cohort structure
expected=set(mp[int(e)] for e in set(egg.tolist()))
rhs=set(lab)|set(mp[e] for e in set(egg.tolist()) if mp[e] not in lab)
print('expected codes',len(expected),'lab',len(lab),'rhs',len(rhs),'exp-rhs',len(expected-rhs),'rhs-exp',len(rhs-expected),list(expected-rhs)[:5])
assert expected==rhs
# check all jpg basenames parse & count eggs per query cohort from dirs
qe={}; qans={}
for p in sorted(glob.glob(A+'/query/pair_*/[AB]/*.jpg')):
    mm=re.search(r'/(pair_\d+)/([AB])/(E\d+)_',p); pr,let,code=mm.group(1),mm.group(2),mm.group(3)
    qe.setdefault((pr,let),set()).add(code)
for pr in [f'pair_{i}' for i in range(1,6)]:
    for let in ['A','B']:
        assert len(qe[(pr,let)])==30, (pr,let,len(qe[(pr,let)]))
print('query cohorts: 10 cohorts x30 eggs; total query eggs',sum(len(v) for v in qe.values()),'unique',len(set().union(*qe.values())))
# map anonymized -> y via private mapping
inv={v:k for k,v in mp.items()}
ans=json.load(open(B+'/cohorts_draw2.json'))['answers']
allok=True
for pr in [f'pair_{i}' for i in range(1,6)]:
    for let in ['A','B']:
        ys=set(int(y[egg==inv[c]][0]) for c in qe[(pr,let)])
        ok=(ys==({1} if ans[pr]==let else {0})); allok&=ok
        print(pr,let,'birthsexes',ys,'expected_female',ans[pr]==let,'OK',ok)
print('cohort homog/answer check',allok)
# every non-query egg labeled; every query egg absent from labels
for i in range(len(egg)):
    e=int(egg[i]); code=mp[e]; isq=any(code in qe[k] for k in qe)
    assert (code in lab)==(not isq), code
print('labels exactly reference eggs: OK')
# every meta row has expected 2 view files: discover by count: expected jpgs = 2*2773
print('expected jpgs',2*len(egg),'actual',len(jpg),'match',len(jpg)==2*len(egg))
print('DONE audit')
