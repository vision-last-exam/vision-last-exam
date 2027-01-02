"""Build query-only V3 blind kit (no reference labels): 300 query eggs in 5 pairs of 30F/30M cohorts.
Uses same anonymized codes and images as final task assets. Writes blind_kit_v3/ + tar.gz + prompt."""
import os, sys, json, tarfile, time
import numpy as np
from PIL import Image
BASE='/home/antares/sexing_vle_sprint'; KIT=BASE+'/blind_kit_v3'
Q=85
if os.path.exists(KIT):
    import shutil; shutil.rmtree(KIT)
meta=np.load(BASE+'/prep/meta.npz',allow_pickle=True)
egg=meta['egg'].astype(int); y=meta['y'].astype(int); stage=meta['stage'].astype(str)
Xw=np.load(BASE+'/prep/Xw.npy',mmap_mode='r'); Xh=np.load(BASE+'/prep/Xh.npy',mmap_mode='r')
coh=json.load(open(BASE+'/cohorts_draw2.json'))
pair_of={}; letter_of={}
for p in coh['pairs']:
    for e in p['A']: pair_of[int(e)]=p['pair']; letter_of[int(e)]='A'
    for e in p['B']: pair_of[int(e)]=p['pair']; letter_of[int(e)]='B'
qe=set(pair_of)
eggs=sorted(set(int(e) for e in egg)); rng=np.random.default_rng(20261230); perm=rng.permutation(len(eggs))
anon={eggs[int(perm[i])]: f'E{i+1:04d}' for i in range(len(eggs))}
n=0
from collections import defaultdict
_cnt=defaultdict(int)
for i in range(len(egg)):
    e=int(egg[i])
    if e not in qe: continue
    d=f'{KIT}/query/{pair_of[e]}/{letter_of[e]}'
    os.makedirs(d,exist_ok=True); code=anon[e]; st=str(stage[i])
    _cnt[(e,st)]+=1; serial=_cnt[(e,st)]
    for view,arr in [('heart',Xh),('wide',Xw)]:
        a=(np.asarray(arr[i]).astype(np.float32)*255.0+0.5).clip(0,255).astype(np.uint8)
        Image.fromarray(a,'L').save(f'{d}/{code}_{st}_{serial:02d}_{view}.jpg',format='JPEG',quality=Q,optimize=True,subsampling=0); n+=1
open(KIT+'/prompt.md','w',encoding='utf-8').write(open(BASE+'/blind_kit_v3_prompt.md',encoding='utf-8').read())
# tar for transfer
tp=BASE+'/blind_kit_v3.tar.gz'
with tarfile.open(tp,'w:gz') as t: t.add(KIT,arcname='blind_kit_v3')
print('blind kit images',n,'tar MB',round(os.path.getsize(tp)/1048576,2),'path',tp,flush=True)
