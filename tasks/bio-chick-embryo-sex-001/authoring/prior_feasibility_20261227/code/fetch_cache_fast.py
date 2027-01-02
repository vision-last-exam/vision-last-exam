"""Fetch one image per (egg, stage) from Zenodo 20316359 via HTTP range, make compact caches, discard raw.
Selection: highest Grade, then lowest Real_ID, main folder before Lower_quality (labels used ONLY to pick the file row,
not to filter by sex). Caches (uint16): heart crop (Mahler: brightest 30x30 box in central 60% of centred square, 2300px -> 512)
and whole-frame downsample 4096x3000 -> 1024x750."""
import csv, io, json, os, struct, sys, zlib, zipfile, urllib.request, hashlib, numpy as np
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__)); import rzip
OUT='/tmp/hshen14_sexing_vle/cache'; os.makedirs(OUT,exist_ok=True)
LAB='/home/hshen14/claude_outbox/2026-12-27_sexing_vle_feasibility/provenance/labels'
UA={'User-Agent':'generic-research-client'}
rows=[]
for st in ['HH19','HH25']:
    for sub,pre in [('',''),('Lower_quality__','lowQ_')]:
        f=f'{LAB}/{st}__{sub}{"lowQ_" if sub else ""}GT_labels_eggs.csv'
        for r in csv.reader(open(f)):
            img,gt,egg,grade,real,stage=map(int,r)
            member=f'{st}/'+('Lower_quality/' if sub else '')+f'{pre}img_{img}.png'
            rows.append(dict(member=member,gt=gt,egg=egg,grade=grade,real=real,stage=st,lowq=int(bool(sub))))
sel={}
for r in rows:
    k=(r['egg'],r['stage']); key=(-r['grade'],r['lowq'],r['real'])
    if k not in sel or key<sel[k][0]: sel[k]=(key,r)
sel=[v[1] for v in sel.values()]
json.dump(sel,open('/tmp/hshen14_sexing_vle/selection.json','w'))
print('selected',len(sel),flush=True)
import pickle
class _I: pass
_idx=pickle.load(open('/tmp/hshen14_sexing_vle/zip_index.pkl','rb'))
zinfo={}
for _k,_v in _idx.items():
    _o=_I(); _o.filename=_k
    for _a,_b in _v.items(): setattr(_o,_a,_b)
    zinfo[_k]=_o
urls={st: f'https://zenodo.org/records/20316359/files/{st}.zip?download=1' for st in ['HH19','HH25']}
print('index loaded',len(zinfo),flush=True)
import threading, time as _t
_lock=threading.Lock(); _last=[0.0]; RATE=float(os.environ.get('REQ_PER_MIN','45'))
def _throttle():
    with _lock:
        now=_t.time(); wait=_last[0]+60.0/RATE-now
        if wait>0: _t.sleep(wait)
        _last[0]=_t.time()
def get(url,a,b):
    _throttle()
    h=dict(UA); h['Range']=f'bytes={a}-{b}'
    import time, random
    for t in range(30):
        try: return urllib.request.urlopen(urllib.request.Request(url,headers=h),timeout=600).read()
        except Exception as e:
            err=e; time.sleep(min(120, 5*(t+1))+random.random()*5)
    raise err
def proc(r):
    try: return _proc(r)
    except Exception as e: return f"{r['stage']}_{r['egg']:04d}", 'FAIL '+repr(e)[:200]
def _proc(r):
    tag=f"{r['stage']}_{r['egg']:04d}"
    if os.path.exists(f'{OUT}/{tag}.npz'): return tag,'cached'
    i=zinfo[r['member']]; url=urls[r['stage']]
    blob=get(url,i.header_offset,i.header_offset+30+len(i.filename)+4096+i.compress_size)
    n,e=struct.unpack('<HH',blob[26:30]); a=30+n+e; raw=blob[a:a+i.compress_size]
    assert len(raw)==i.compress_size
    data=zlib.decompress(raw,-15) if i.compress_type==8 else raw
    assert zlib.crc32(data)&0xffffffff==i.CRC, 'crc'
    im=np.array(Image.open(io.BytesIO(data)))  # (3000,4096) uint16
    H,W=im.shape; x0=(W-H)//2; sq=im[:,x0:x0+H].astype(np.float32)
    from scipy.ndimage import uniform_filter
    bf=uniform_filter(sq,30); c0=int(H*0.2); c1=int(H*0.8)
    sub=bf[c0:c1,c0:c1]; yy,xx=np.unravel_index(np.argmax(sub),sub.shape); yy+=c0; xx+=c0
    half=1150; y0=min(max(yy-half,0),H-2300); xa=min(max(xx-half,0),H-2300)
    crop=sq[y0:y0+2300,xa:xa+2300]
    crop512=np.array(Image.fromarray(crop).resize((512,512),Image.BILINEAR)).astype(np.uint16)
    full=np.array(Image.fromarray(im.astype(np.float32)).resize((1024,750),Image.BILINEAR)).astype(np.uint16)
    np.savez_compressed(f'{OUT}/{tag}.npz',crop=crop512,full=full,heart=np.array([yy,xx+x0]),
        sha256=hashlib.sha256(data).hexdigest())
    return tag,'ok'
with ThreadPoolExecutor(int(sys.argv[1]) if len(sys.argv)>1 else 12) as ex:
    for k,(t,s) in enumerate(ex.map(proc,sel)):
        if k%50==0: print(k,t,s,flush=True)
print('done',flush=True)
