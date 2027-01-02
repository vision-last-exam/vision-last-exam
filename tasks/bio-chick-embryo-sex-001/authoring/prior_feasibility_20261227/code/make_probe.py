import json,glob,hashlib,os,numpy as np,csv
from PIL import Image
sel=json.load(open('/tmp/hshen14_sexing_vle/selection.json'))
lab={(r['egg'],r['stage']):r for r in sel}
have=sorted(glob.glob('/tmp/hshen14_sexing_vle/cache/HH19_*.npz'))
pool=[]
for f in have:
    e=int(os.path.basename(f)[5:9]); r=lab[(e,'HH19')]
    if r['grade']==5: pool.append(r)
H=lambda s:hashlib.sha256(s.encode()).hexdigest()
ex,qs=[],[]
for g in [1,0]:
    eg=sorted([r for r in pool if r['gt']==g],key=lambda r:H(f"vle-sex-probe-{r['egg']}"))
    ex+=eg[:4]; qs+=eg[4:12]
qs=sorted(qs,key=lambda r:H(f"vle-sex-probe-order-{r['egg']}"))
out='blind/kit'; key={}
def save(r,name):
    a=np.load(f"/tmp/hshen14_sexing_vle/cache/HH19_{r['egg']:04d}.npz")['crop'].astype(float)
    lo,hi=np.percentile(a,[0.5,99.5]); b=(np.clip((a-lo)/(hi-lo),0,1)*255).astype(np.uint8)
    Image.fromarray(b).save(f'{out}/{name}.png')
for i,r in enumerate(ex): save(r,f'E{i+1}'); key[f'E{i+1}']=('female' if r['gt'] else 'male',r['egg'])
for i,r in enumerate(qs): save(r,f'Q{i+1:02d}'); key[f'Q{i+1:02d}']=('female' if r['gt'] else 'male',r['egg'])
os.makedirs('blind/key_private',exist_ok=True)
json.dump(key,open('blind/key_private/probe_key.json','w'),indent=1)
print('pool',len(pool),'F',sum(r['gt'] for r in pool),{k:v[0] for k,v in key.items() if k.startswith('E')})
