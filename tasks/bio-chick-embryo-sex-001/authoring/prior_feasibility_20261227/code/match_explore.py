"""PREREG Amendment 2: label-free cross-stage same-egg matching baselines (no sex labels used)."""
import json, glob, os, numpy as np, torch, torchvision, torch.nn as nn
from PIL import Image
from scipy.optimize import linear_sum_assignment
torch.set_num_threads(8)
C='/tmp/hshen14_sexing_vle/cache'; ROOT='/home/hshen14/claude_outbox/2026-12-27_sexing_vle_feasibility'
e19={int(os.path.basename(f)[5:9]) for f in glob.glob(f'{C}/HH19_*.npz')}; e25={int(os.path.basename(f)[5:9]) for f in glob.glob(f'{C}/HH25_*.npz')}
eggs=sorted(e19&e25); print('paired',len(eggs))
dev=torch.device('cuda:0'); net=torchvision.models.resnet18(); net.load_state_dict(torch.load(os.path.expanduser('~/.cache/torch/hub/checkpoints/resnet18-f37072fd.pth'))); net.fc=nn.Identity(); net.eval().to(dev)
def to8(a):
    a=a.astype(np.float64); lo,hi=np.percentile(a[a>0] if (a>0).any() else a,[0.5,99.5]); return np.clip((a-lo)/(hi-lo),0,1)
def emb(img, rotinv):
    t=torch.from_numpy(np.array(Image.fromarray((img*255).astype(np.uint8)).resize((224,224),Image.BILINEAR))).float().div(255)
    t=((t-0.449)/0.226)[None,None].repeat(1,3,1,1).to(dev)
    with torch.no_grad():
        if not rotinv: return net(t)[0].cpu().numpy()
        zs=[net(torch.flip(torch.rot90(t,k,(2,3)),(3,)) if f else torch.rot90(t,k,(2,3)))[0] for k in range(4) for f in (0,1)]
        return torch.stack(zs).mean(0).cpu().numpy()
F={}
for st in ('HH19','HH25'):
    for e in eggs:
        d=np.load(f'{C}/{st}_{e:04d}.npz'); full=d['full']; crop=d['crop']; fm=full[full>0].astype(float)
        stats=np.r_[[fm.mean(),fm.std()],np.percentile(fm,[1,5,25,50,75,95,99]),np.histogram(fm,bins=32,range=(0,np.percentile(fm,99.9)))[0]/fm.size]
        F[(st,e)]=dict(stats=stats,full=emb(to8(full),False),crop=emb(to8(crop),False),full_ri=emb(to8(full),True),crop_ri=emb(to8(crop),True))
print('features done',flush=True)
def sim(kind,a,b):
    A=np.stack([F[('HH19',e)][kind] for e in a]); B=np.stack([F[('HH25',e)][kind] for e in b])
    if kind=='stats':
        mu=np.stack([F[k]['stats'] for k in F]).mean(0); sd=np.stack([F[k]['stats'] for k in F]).std(0)+1e-9
        A=(A-mu)/sd; B=(B-mu)/sd; return -((A[:,None]-B[None])**2).sum(-1)
    A=A/np.linalg.norm(A,axis=1,keepdims=True); B=B/np.linalg.norm(B,axis=1,keepdims=True); return A@B.T
rng=np.random.default_rng(0)
sets={'random':[list(rng.choice(eggs,12,replace=False)) for _ in range(200)],
      'same_batch':[eggs[i:i+12] for i in range(0,len(eggs)-11,13)][:60]}
res={}
for sname,S in sets.items():
    for kind in ('stats','full','crop','full_ri','crop_ri'):
        ex=0; it=0
        for s in S:
            perm=rng.permutation(12); b=[s[j] for j in perm]
            r,c=linear_sum_assignment(-sim(kind,s,b)); ok=sum(b[c[i]]==s[i] for i in range(12)); ex+=ok==12; it+=ok
        res[f'{sname}/{kind}']={'exact_rate':ex/len(S),'item_acc':it/(12*len(S)),'n_sets':len(S)}
        print(sname,kind,res[f'{sname}/{kind}'],flush=True)
json.dump(res,open(f'{ROOT}/analysis/match_explore.json','w'),indent=1)
