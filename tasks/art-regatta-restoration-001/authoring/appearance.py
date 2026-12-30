"""Measure diagnostic performance, with privileged layout truth only for evaluation."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'solution'))
from inspect_film import WINDOWS,register,measure,sightings,sample,cv2,np
from scipy.spatial.distance import cdist
import json
book=json.load(open(sys.argv[1]))
film=sys.argv[2]
r=register(measure(film))
where=sightings(r)
frames=sample(film,{round(t) for line in where for t in line}.union({452+28*j for j in range(6)}))
window=[(63,315,106,117),(478,327,109,68),(440,210,100,117),(297,159,143,136),(173,203,100,130)]
def encode(im):
    g=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY)
    vals=cv2.resize(g,(36,36),interpolation=cv2.INTER_AREA).astype(float)
    mag=np.abs(np.fft.rfft2(vals-vals.mean()))[:12,:12]
    return [np.mean(im,axis=(0,1)),vals.ravel(),mag.ravel()]
modes=['color','pixel','fft']
out=np.zeros((3,5),int)
balanced=np.zeros_like(out)
bands=[[] for _ in modes]
from solve import physical
from search import fits
for i,(x,y,w,h) in enumerate(WINDOWS):
    sx,sy,sw,sh=window[i]
    vals=[];refs=[]
    for j,t in enumerate(where[i]):
        im=frames[round(t)]
        vals.append(encode(im[y-h//2:y+h//2,x-w//2:x+w//2]))
        page=frames[452+28*(j//4)]
        u,v=sx+109+(j%2)*622,sy+16+(j%4//2)*496
        roi=page[v-sh//2:v+sh//2,u-sw//2:u+sw//2]
        refs.append(encode(roi[:,::-1]))
    classes=np.array([(n>>(4-i))&1 for n in book['suite']])
    reality=np.array([book['carriers'][i]['stations'][(-j*int(np.sign(r[i,0,0])))%24] for j in range(24)])
    for m in range(3):
        d=cdist([f[m] for f in vals],[f[m] for f in refs],'euclidean' if m==0 else 'correlation')
        pred=classes[d.argmin(axis=1)]
        out[m,i]=np.sum(pred==reality)
        # Generous shortcut variant even knows exact margins.
        pref=d[:,classes==0].min(1)-d[:,classes==1].min(1)
        adj=np.argsort(np.argsort(pref))>=12
        balanced[m,i]=np.sum(adj==reality)
        bands[m].append(adj.astype(int).tolist())
for m,v in zip(modes,out): print(m,v,sum(v))
signs=np.sign(r[:,0,0])
plates=[tuple(map(int,f'{x:05b}')) for x in book['suite']]
for i,method in enumerate(modes):
    w=physical(bands[i],signs)
    print('balanced',method,sum(balanced[i]),'exact restorations',len(list(fits(w,plates))))
