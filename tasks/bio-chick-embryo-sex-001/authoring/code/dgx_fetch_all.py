"""Fetch ALL 2773 released Mahler images on DGX via Zenodo HTTP range reads; rebuild exact s0_prep caches.
Usage: python dgx_fetch_all.py [threads] [limit]"""
import os, sys, io, json, csv, time, zlib, struct, hashlib, pickle, random
import urllib.request
import numpy as np
from concurrent.futures import ThreadPoolExecutor, as_completed
from PIL import Image
import cv2
from skimage.transform import resize
cv2.setNumThreads(1)
BASE='/home/antares/sexing_vle_sprint'
CODE=BASE+'/outbox_1227/code'; sys.path.insert(0,CODE)
import rzip
LAB=BASE+'/outbox_1227/provenance/labels'
CACHE=BASE+'/cache_all'; os.makedirs(CACHE,exist_ok=True)
IDX=BASE+'/zip_index.pkl'
UA={'User-Agent':'generic-research-client'}

def build_index():
    if os.path.exists(IDX):
        return pickle.load(open(IDX,'rb'))
    idx={}
    for st in ['HH19','HH25']:
        t=time.time(); z=rzip.open_zip(st); print(st,'opened',len(z.infolist()),round(time.time()-t,1),flush=True)
        for i in z.infolist():
            idx[i.filename]=dict(header_offset=i.header_offset,compress_size=i.compress_size,compress_type=i.compress_type,CRC=i.CRC,file_size=i.file_size)
    pickle.dump(idx,open(IDX+'.tmp','wb')); os.replace(IDX+'.tmp',IDX)
    return idx

def read_rows():
    rows=[]
    for st in ['HH19','HH25']:
        for sub, fn, pre, folder in [('main', f'{st}__GT_labels_eggs.csv','img_',st), ('lowq', f'{st}__Lower_quality__lowQ_GT_labels_eggs.csv','lowQ_img_',st+'/Lower_quality')]:
            with open(f'{LAB}/{fn}') as f:
                for r in csv.reader(f):
                    if not r: continue
                    img,gt,egg,grade,real,stage=map(int,r)
                    member=f'{folder}/{pre}{img}.png'
                    rows.append(dict(stage=st,sub=sub,img=img,gt=gt,egg=egg,grade=grade,real=real,stage_no=stage,member=member))
    return rows

_thread_lock=__import__('threading').Lock()
_last=[0.0]; RATE=float(os.environ.get('REQ_PER_MIN','120'))
def throttle():
    with _thread_lock:
        wait=_last[0]+60.0/RATE-time.time()
        if wait>0: time.sleep(wait)
        _last[0]=time.time()

def get(url,a,b):
    throttle(); h=dict(UA); h['Range']=f'bytes={a}-{b}'
    for t in range(12):
        try: return urllib.request.urlopen(urllib.request.Request(url,headers=h),timeout=120).read()
        except Exception as e:
            time.sleep(min(30,3*(t+1))+random.random()); err=e
    raise err

URLS={st:f'https://zenodo.org/records/20316359/files/{st}.zip?download=1' for st in ['HH19','HH25']}

def proc(r, zinfo):
    tag=f"{r['stage']}_{r['sub']}_{r['img']:04d}"
    outp=f'{CACHE}/{tag}.npz'
    if os.path.exists(outp): return tag,'cached'
    i=zinfo[r['member']]
    blob=get(URLS[r['stage']], i['header_offset'], i['header_offset']+30+len(i['filename'] if 'filename' in i else r['member'])+4096+i['compress_size'])
    n,e=struct.unpack('<HH',blob[26:30]); a=30+n+e; raw=blob[a:a+i['compress_size']]
    data=zlib.decompress(raw,-15) if i['compress_type']==8 else raw
    assert zlib.crc32(data)&0xffffffff==i['CRC']
    I=np.array(Image.open(io.BytesIO(data)))
    if I.ndim==3: I=I[...,0]
    H,W=I.shape
    If=I.astype(np.float32)
    # d256
    Hb,Wb=H//4,W//4
    blk=If[:Hb*4,:Wb*4].reshape(Hb,4,Wb,4).mean((1,3))/65535.0
    w=int(round(blk.shape[1]*256/blk.shape[0]))
    R=resize(blk,(256,w),anti_aliasing=True,preserve_range=True); o=(w-336)//2
    d256=R[:,o:o+336].astype(np.float16) if w>=336 else np.pad(R,((0,0),(0,336-w))).astype(np.float16)
    # heart + h512
    s=min(H,W); y0=(H-s)//2; x0=(W-s)//2; S=If[y0:y0+s,x0:x0+s]
    B=cv2.boxFilter(S,-1,(30,30),normalize=True,borderType=cv2.BORDER_REFLECT)
    aa,bb=int(0.2*s),int(0.8*s); rr=B[aa:bb,aa:bb]
    cy,cx=np.unravel_index(np.argmax(rr),rr.shape); cy=int(cy)+aa+y0; cx=int(cx)+aa+x0
    h=1150; yy0=int(np.clip(cy-h,0,H-2*h)); xx0=int(np.clip(cx-h,0,W-2*h))
    C=If[yy0:yy0+2*h,xx0:xx0+2*h]
    h512=cv2.resize(C,(512,512),interpolation=cv2.INTER_AREA)/65535.0
    np.savez_compressed(outp,h512=h512.astype(np.float16),d256=d256,heart=np.array([cy,cx],np.int32),
                        sha256=hashlib.sha256(data).hexdigest(),stage=r['stage'],sub=r['sub'],img=r['img'],egg=r['egg'],gt=r['gt'],grade=r['grade'],real=r['real'])
    return tag,'ok'

def main():
    nthreads=int(sys.argv[1]) if len(sys.argv)>1 else 16
    limit=int(sys.argv[2]) if len(sys.argv)>2 else 0
    idx=build_index(); zinfo={k:dict(v,filename=k) for k,v in idx.items()}
    rows=read_rows()
    if limit: rows=rows[:limit]
    print('rows',len(rows),'index',len(zinfo),flush=True)
    t0=time.time(); ok=0; fail=0; cached=0
    with ThreadPoolExecutor(nthreads) as ex:
        futs={ex.submit(proc,r,zinfo):r for r in rows}
        for k,f in enumerate(as_completed(futs),1):
            try:
                tag,st=f.result(); 
                if st=='ok': ok+=1
                else: cached+=1
            except Exception as e:
                fail+=1; tag=str(futs[f].get('member')); print('FAIL',tag,repr(e),flush=True)
            if k%50==0: print(k,'ok',ok,'cached',cached,'fail',fail,'elapsed',round(time.time()-t0,1),flush=True)
    print('DONE ok',ok,'cached',cached,'fail',fail,'elapsed',round(time.time()-t0,1),flush=True)

if __name__=='__main__':
    main()
