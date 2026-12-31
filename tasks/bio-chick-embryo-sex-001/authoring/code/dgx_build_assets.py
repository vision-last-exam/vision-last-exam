"""Build the VLE task environment assets from full 2773-image prep.
- heart view: uint8 round(Xh*255), JPEG; wide: uint8 round(Xw*255), JPEG.
- reference eggs = all non-query eggs (951); query = 300 eggs of draw2 in 5 pairs of 30F/30M cohorts.
- anonymized egg codes; labels.csv for reference only; no original metadata in assets.
"""
import os, sys, json, glob, hashlib, shutil, time
import numpy as np
from PIL import Image
BASE='/home/antares/sexing_vle_sprint'
TASK=BASE+'/packet/tasks/bio-chick-embryo-sex-001'
ASSET=TASK+'/environment/assets'
Q=85
import shutil
if os.path.isdir(ASSET): shutil.rmtree(ASSET)
for d in ['reference/images','query']: os.makedirs(ASSET+'/'+d,exist_ok=True)
meta=np.load(BASE+'/prep/meta.npz',allow_pickle=True)
egg=meta['egg'].astype(int); y=meta['y'].astype(int); stage=meta['stage'].astype(str); sub=meta['sub'].astype(str); img=meta['img'].astype(int); grade=meta['grade']; real=meta['real']
Xw=np.load(BASE+'/prep/Xw.npy',mmap_mode='r'); Xh=np.load(BASE+'/prep/Xh.npy',mmap_mode='r')
coh=json.load(open(BASE+'/cohorts_draw2.json'))
pair_of={}; letter_of={}
for p in coh['pairs']:
    for e in p['A']: pair_of[int(e)]=p['pair']; letter_of[int(e)]='A'
    for e in p['B']: pair_of[int(e)]=p['pair']; letter_of[int(e)]='B'
qe=set(pair_of)
print('query eggs',len(qe),'prep rows',len(egg),flush=True)
# anonymized egg codes
eggs=sorted(set(int(e) for e in egg)); rng=np.random.default_rng(20261230); perm=rng.permutation(len(eggs))
# egg codes assigned by permuted order: code E0001 = eggs[perm[0]], etc.
anon={eggs[int(perm[i])]: f'E{i+1:04d}' for i in range(len(eggs))}
assert len(anon)==1251
label_rows=[]
from collections import defaultdict
_cnt=defaultdict(int)
for i in range(len(egg)):
    e=int(egg[i]); code=anon[e]; st=str(stage[i]); v=(str(sub[i]))
    _cnt[(e,st)]+=1; serial=_cnt[(e,st)]
    if e in qe:
        p=pair_of[e]; L=letter_of[e]
        d=f'{ASSET}/query/{p}/{L}'
        os.makedirs(d,exist_ok=True)
        base=f'{d}/{code}_{st}_{serial:02d}'
    else:
        d=f'{ASSET}/reference/images'
        base=f'{d}/{code}_{st}_{serial:02d}'
    for view,arr in [('heart',Xh),('wide',Xw)]:
        a=(np.asarray(arr[i]).astype(np.float32)*255.0+0.5).clip(0,255).astype(np.uint8)
        Image.fromarray(a,'L').save(base+f'_{view}.jpg',format='JPEG',quality=Q,optimize=True,subsampling=0)
# labels.csv for reference eggs only
lab={}
for i in range(len(egg)):
    e=int(egg[i])
    if e not in qe:
        lab[anon[e]]=('female' if int(y[i])==1 else 'male')
assert len(lab)==951
with open(f'{ASSET}/reference/labels.csv','w',newline='') as f:
    f.write('egg_id,sex\n')
    for k in sorted(lab): f.write(f'{k},{lab[k]}\n')
# private mapping outside assets
os.makedirs(TASK+'/authoring',exist_ok=True)
json.dump(dict(egg_to_anon=anon,query_eggs=list(pair_of),cohorts_src=coh.get('answers')),open(TASK+'/authoring/private_mapping.json','w'),indent=1)
# stats
tot=0; n=0
for p in glob.glob(ASSET+'/**/*',recursive=True):
    if os.path.isfile(p): tot+=os.path.getsize(p); n+=1
print('files',n,'bytes',tot,'MiB',round(tot/1048576,2),flush=True)
print('ref images',len(glob.glob(ASSET+'/reference/images/*')),'query images',len(glob.glob(ASSET+'/query/*/*/*')))
print('label head',open(f'{ASSET}/reference/labels.csv').read().splitlines()[:4])
print('DONE')
