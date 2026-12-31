"""Read-only offline check of source IDs, native video packet digests and chronology.
python heritage.py TASK_ROOT SOURCE_CACHE answer.json
See README for the cache layout. No network, camera control, or source sound required.
"""
from pathlib import Path
from collections import Counter
import csv,hashlib,json,sys,re,itertools
from PIL import Image
import numpy as np
import cv2 as cv
cv.setNumThreads(1)
task,raw,sub=map(Path,sys.argv[1:4]);workspace=task/'environment/assets'
load=lambda p:json.loads(p.read_text())
sha=lambda b:hashlib.sha256(b).hexdigest()
read=lambda p:sha(p.read_bytes())
index=load(task/'authoring/archive.json')['clips']
cross={};tails=0;quality=[];views=0
def frames(f):
    stream=cv.VideoCapture(str(f),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1])
    while True:
        ok,z=stream.read()
        if not ok:break
        yield z
    stream.release()
for k,a in index.items():
    n=int(re.search(r'ta_i_seg_(\d+).mp4$',a['source'])[1])
    assert n not in cross;cross[n]=k
    assert a['mp4_sha256']==read(workspace/(k+'.mp4'))
    assert a['webp_sha256']==read(workspace/(k+'.webp'))
    stream=sorted((raw/str(n)).glob('*.h264'))
    assert [int(s.stem) for s in stream]==list(range(0,len(a['video_ranges'])*30,30))
    assert sha(b''.join(p.read_bytes() for p in stream))==a['annexb_sha256']
    trail=raw/'real'/(k+'.h264')
    assert read(trail)==a['tail_sha256']
    assert trail.read_bytes().startswith(stream[-1].read_bytes())
    for v,name in zip(frames(workspace/(k+'.mp4')),stream,strict=True):
        pic=next(frames(name))
        assert v.shape==pic.shape==(1080,1920,3)
        quality.append(float(cv.PSNR(pic,v)))
        views+=1
    count=0
    for i,p in enumerate(frames(trail)):
        if i==0:assert np.array_equal(pic,p)
        count+=1
    assert count==30
    src=Image.fromarray(p[300:840,920:1920,::-1]).resize((780,421),Image.Resampling.LANCZOS)
    current=np.asarray(Image.open(workspace/(k+'.webp')))
    tails+=1
    assert cv.PSNR(np.array(src),current)>31
assert views==134 and set(cross)==set(range(105,127))
also={}
with (raw/'manifest.csv').open(encoding='utf-8-sig') as f:
    lookup={v['frame_id']:v for v in csv.DictReader(f)}
for file in sorted((raw/'sequestered').glob('*.png')):
    key=file.name.split('__')[0];row=lookup[key]
    n=int(row['source_video'].split('_')[-1].split('.')[0])
    assert row['image_sha256']==read(file)
    assert int(row['frame_index'])%30!=0
    assert n in cross
    also[key]=[cross[n],n,int(row['frame_index'])]
gt=load(task/'tests/gt.json')['order'];obs=load(sub)['order']
assert sorted(obs)==sorted(gt)
unroll=lambda v:v[:11]+['X']+v[11:]
gold=unroll(gt);guess=unroll(obs)
assert [cross[k] for k in sorted(cross)]==gold
inverted=[(x,y) for x,y in itertools.combinations(gold,2) if guess.index(x)>guess.index(y)]
true_edges=set(zip(gold,gold[1:]));trial_edges=set(zip(guess,guess[1:]))
print(json.dumps(dict(checked_frames=views,terminal_exposures=tails,native_intermediate_exposures=tails*28,
  min_psnr=round(min(quality),5),extra_exposures=len(also),supplementary_sources=also,
  order=gold,submission=guess,inverted=inverted,missing=sorted(true_edges-trial_edges),unexpected=sorted(trial_edges-true_edges),
  positions_correct=sum(a==b for a,b in zip(obs,gt)),directed_links_correct=len(true_edges&trial_edges)),indent=2))
