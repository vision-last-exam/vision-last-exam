"""Parent PREREG both-day GoogLeNet reference reproduction on frozen V2 query draws.
Trains on BOTH HH19+HH25 images of all non-query eggs; evaluates HH19-query accuracy (primary)
and both-day accuracy (secondary). Logs every run; no outcome-based selection."""
import os, sys, json, time, math, glob
import numpy as np, torch, torch.nn as nn, torch.nn.functional as F, torchvision
from sklearn.metrics import roc_auc_score
ROOT='/home/hshen14/claude_outbox/2026-12-27_sexing_vle_feasibility'
CACHE='/tmp/hshen14_sexing_vle/cache'
OUT=ROOT+'/analysis/gnet_bothday'; os.makedirs(OUT, exist_ok=True)
dev='cuda:0'; torch.set_num_threads(8)
sel=json.load(open('/tmp/hshen14_sexing_vle/selection.json'))
r19=sorted([r for r in sel if r['stage']=='HH19'], key=lambda r:r['egg'])
r25=sorted([r for r in sel if r['stage']=='HH25'], key=lambda r:r['egg'])
e19=np.array([r['egg'] for r in r19]); e25=np.array([r['egg'] for r in r25])
y19=np.array([r['gt'] for r in r19],np.float32); y25=np.array([r['gt'] for r in r25],np.float32)
d19=dict(zip(e19,y19)); assert all(d19[e]==y for e,y in zip(e25,y25) if e in d19)

def build(rows, stage):
    n=len(rows); W=np.zeros((n,256,256),np.float16); H=np.zeros((n,256,256),np.float16)
    for i,r in enumerate(rows):
        z=np.load(f"{CACHE}/{stage}_{r['egg']:04d}.npz")
        full=torch.from_numpy(z['full'].astype(np.float32))[None,None]
        d=torch.nn.functional.interpolate(full,size=(256,349),mode='bilinear',align_corners=False,antialias=True)[0,0].numpy()
        d=d[:,6:342]
        yy,xx=z['heart']; yd=int(round(yy*256/3000)); xd=int(round(xx*256/3000))-6
        P=np.zeros((512,592),np.float32); P[128:384,128:464]=d; c=P[yd:yd+256,xd:xd+256]
        q=np.quantile(c[c>0][::5],0.75) if (c>0).any() else 1.0
        W[i]=np.clip(c/q,0,4)/4
        cr=torch.from_numpy(z['crop'].astype(np.float32)/65535.0)[None,None]
        h=F.avg_pool2d(cr,2)[0,0].numpy()
        q2=np.quantile(h[h>0][::5],0.75) if (h>0).any() else 1.0
        H[i]=np.clip(h/q2,0,4)/4
    return W,H

print('loading HH19...',flush=True); t0=time.time()
W19,H19=build(r19,'HH19'); print('HH19 built',round(time.time()-t0,1),flush=True)
print('loading HH25...',flush=True); t0=time.time()
W25,H25=build(r25,'HH25'); print('HH25 built',round(time.time()-t0,1),flush=True)
Xall={'wide':np.concatenate([W19,W25]),'heart':np.concatenate([H19,H25])}
y_all=np.r_[y19,y25]; egg_all=np.r_[e19,e25]; stg_all=np.r_[np.zeros(len(e19)),np.ones(len(e25))]
n19=len(e19)
egg_to_q=np.array([np.nonzero(e25==e)[0][0] if (e25==e).any() else -1 for e in e19])

def aug(x):
    B=x.shape[0]; d=x.device
    th=torch.rand(B,device=d)*2*math.pi; s=0.9+0.2*torch.rand(B,device=d); fl=(torch.rand(B,device=d)<0.5).float()*2-1
    c,si=torch.cos(th)/s,torch.sin(th)/s
    A=torch.stack([torch.stack([c*fl,-si,(torch.rand(B,device=d)-0.5)*0.1],1),torch.stack([si*fl,c,(torch.rand(B,device=d)-0.5)*0.1],1)],1)
    x=F.grid_sample(x,F.affine_grid(A,x.shape,align_corners=False),align_corners=False)
    gam=torch.exp((torch.rand(B,1,1,1,device=d)-0.5)*2*math.log(1.3))
    return (torch.cat([x[:, :1].clamp(0,1)**gam,x[:,1:]],1)-0.25)/0.2

def make_model():
    g=torchvision.models.googlenet(weights=None,aux_logits=False,init_weights=False)
    sd=torch.load(os.path.expanduser('~/.cache/torch/hub/checkpoints/googlenet-1378be20.pth'),map_location='cpu')
    g.load_state_dict({k:v for k,v in sd.items() if not k.startswith('aux')},strict=False)
    w=g.conv1.conv.weight.data.sum(1,keepdim=True); g.conv1.conv=nn.Conv2d(1,64,7,2,3,bias=False); g.conv1.conv.weight.data=w
    g.transform_input=False; g.fc=nn.Sequential(nn.Dropout(0.3),nn.Linear(1024,1))
    return g

def tta(m,Xq,bs=128):
    m.eval(); out=[]
    with torch.no_grad(), torch.autocast('cuda',dtype=torch.bfloat16):
        for i in range(0,len(Xq),bs):
            x=Xq[i:i+bs].float(); n=lambda t:(t-0.25)/0.2
            p=sum(torch.sigmoid(m(n(t)).float()[:,0]) for t in (x,torch.flip(x,[3]),torch.flip(x,[2]),torch.rot90(x,1,[2,3])))
            out.append((p/4).cpu())
    return torch.cat(out).numpy()

RESULTS=OUT+'/results.jsonl'
def train_one(view, seed, draw, EP=30):
    Xg=torch.from_numpy(Xall[view])[:,None].to(dev); yt=torch.tensor(y_all,device=dev)
    dj=json.load(open(f'{ROOT}/analysis/v2/draw{draw}_nq150.json'))
    qe=np.array(dj['R']['query_eggs']); qy=np.array(dj['R']['query_y'],np.int32)
    te=np.array([np.nonzero(e19==e)[0][0] for e in qe]); te25=egg_to_q[te]
    qset=set(int(e) for e in qe)
    tr=np.array([i for i in range(len(egg_all)) if int(egg_all[i]) not in qset])
    qmask_h19=np.zeros(len(egg_all),bool); qmask_h19[te]=True
    assert len(te)==300 and qmask_h19.sum()==300
    assert len(tr)==len(egg_all)-(300+int((te25>=0).sum()))
    assert np.array_equal(y19[te].astype(int),qy)
    t=time.time(); torch.manual_seed(5000+97*seed+10*draw)
    m=make_model().to(dev); bs=32; nb=len(tr)//bs
    hp=[p for n_,p in m.named_parameters() if n_.startswith('fc')]; bp=[p for n_,p in m.named_parameters() if not n_.startswith('fc')]
    opt=torch.optim.AdamW([{'params':bp,'lr':3e-4},{'params':hp,'lr':3e-4}],weight_decay=0.05)
    sch=torch.optim.lr_scheduler.OneCycleLR(opt,3e-4,total_steps=EP*nb,pct_start=0.1)
    trg=torch.tensor(tr,device=dev)
    for ep in range(EP):
        m.train(); perm=trg[torch.randperm(len(tr),device=dev)]
        for b in range(nb):
            ii=perm[b*bs:(b+1)*bs]; xb=aug(Xg[ii].float()); yb=yt[ii]
            with torch.autocast('cuda',dtype=torch.bfloat16):
                o_=m(xb).float(); loss=F.binary_cross_entropy_with_logits(o_[:,0],yb)
            opt.zero_grad(set_to_none=True); loss.backward(); opt.step(); sch.step()
    te_t=torch.tensor(te,device=dev); p19=tta(m,Xg[te_t])
    p25=np.full(300,np.nan,np.float32); has=te25>=0
    if has.any():
        p25[has]=tta(m,Xg[torch.tensor(n19+te25[has],device=dev)])
    # metrics HH19-only primary
    pred=(p19>0.5).astype(int); acc19=int((pred==qy).sum()); auc19=float(roc_auc_score(qy,p19))
    # both-day secondary: mean logit over HH19 + HH25(if exists)
    lg=lambda p: np.log(np.clip(p,1e-4,1-1e-4)/np.clip(1-p,1e-4,1-1e-4))
    s=lg(p19).copy(); cnt=np.ones(300)
    s[has]+=lg(p25[has]); cnt[has]=2; s=s/cnt
    accb=int(((s>0).astype(int)==qy).sum()); aucb=float(roc_auc_score(qy,s))
    res=dict(view=view,seed=seed,draw=draw,n_train=len(tr),correct_hh19=acc19,acc_hh19=acc19/300,auc_hh19=auc19,
             pass_hh19=bool(acc19>=171),correct_bothdays=accb,acc_bothdays=accb/300,auc_bothdays=aucb,
             n_with_hh25=int(has.sum()),secs=round(time.time()-t,1))
    json.dump(res,open(f'{OUT}/{view}_s{seed}_d{draw}.json','w'),indent=1)
    np.savez(f'{OUT}/{view}_s{seed}_d{draw}.npz',p19=p19,p25=p25,qe=qe,qy=qy)
    open(RESULTS,'a').write(json.dumps(res)+'\n')
    print(json.dumps(res),flush=True)

if __name__=='__main__':
    plan=sys.argv[1:] or ['wide:0','heart:0','wide:1','heart:1']
    for item in plan:
        view,seed=item.split(':'); seed=int(seed)
        for draw in range(5):
            try: train_one(view,seed,draw)
            except Exception as e:
                import traceback; traceback.print_exc(); print('FAILED',item,draw,flush=True)
    print('ALLDONE bothday',flush=True)
