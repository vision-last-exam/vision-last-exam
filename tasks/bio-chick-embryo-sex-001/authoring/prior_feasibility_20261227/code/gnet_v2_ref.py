"""Parent-side independent check: does the 12-14 GoogLeNet-wide reference (single seed) reach >=171/300
on the worker's PREREG V2 HH19 query draws, when trained only on that draw's 841 labelled HH19 eggs?
This is a NEW post-hoc reference check (NOT part of the preregistered ResNet18 V2 decision)."""
import os, sys, json, time, math
import numpy as np, torch, torch.nn as nn, torch.nn.functional as F, torchvision
ROOT='/home/hshen14/claude_outbox/2026-12-27_sexing_vle_feasibility'
CACHE='/tmp/hshen14_sexing_vle/cache'
OUT=ROOT+'/analysis/gnet_ref'; os.makedirs(OUT, exist_ok=True)
dev='cuda:0'; torch.set_num_threads(8)
sel=json.load(open('/tmp/hshen14_sexing_vle/selection.json'))
rows=sorted([r for r in sel if r['stage']=='HH19'], key=lambda r:r['egg'])
eggs=np.array([r['egg'] for r in rows]); y=np.array([r['gt'] for r in rows], np.float32)
print('rows',len(rows),flush=True)
# ---------- build wide-view inputs exactly in the spirit of q_models9.load_wide ----------
t0=time.time(); X=np.zeros((len(rows),256,256),np.float16); HEART=np.zeros((len(rows),2),np.int64)
for i,r in enumerate(rows):
    z=np.load(f"{CACHE}/HH19_{r['egg']:04d}.npz")
    full=z['full'].astype(np.float32); yy,xx=z['heart']; HEART[i]=(yy,xx)
Xfull=None
# two-pass: resize wide then crop around heart; (256,336) centre strip of a 256-row, 349-col frame)
for i,r in enumerate(rows):
    z=np.load(f"{CACHE}/HH19_{r['egg']:04d}.npz")
    full=torch.from_numpy(z['full'].astype(np.float32))[None,None]
    d=torch.nn.functional.interpolate(full,size=(256,349),mode='bilinear',align_corners=False,antialias=True)[0,0].numpy()
    d=d[:,6:342]  # (349-336)//2=6
    yy,xx=HEART[i]
    yd=int(round(yy*256/3000)); xd=int(round(xx*256/3000))-6
    P=np.zeros((512,592),np.float32); P[128:384,128:464]=d
    c=P[yd:yd+256,xd:xd+256]
    q=np.quantile(c[c>0][::5],0.75) if (c>0).any() else 1.0
    X[i]=np.clip(c/q,0,4)/4
print('loaded wide X',X.shape,round(time.time()-t0,1),'s',flush=True)

# ---------- model/aug (verbatim logic from q_models9/s1_cnn) ----------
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

Xg=torch.from_numpy(X)[:,None].to(dev); yt=torch.tensor(y,device=dev)

def train_eval(draw, seed=0, EP=30):
    dj=json.load(open(f'{ROOT}/analysis/v2/draw{draw}_nq150.json'))
    qe=np.array(dj['R']['query_eggs']); qy=np.array(dj['R']['query_y'],np.float32)
    te=np.array([np.nonzero(eggs==e)[0][0] for e in qe]); tr=np.array([i for i in range(len(eggs)) if i not in set(te.tolist())])
    assert len(te)==300 and len(tr)==841 and np.array_equal(y[te],qy)
    t=time.time(); torch.manual_seed(5000+97*seed+10*draw)  # matches q_models9 seed formula for rep=draw, SO=seed, fold unused below
    m=make_model().to(dev); bs=32; nb=len(tr)//bs
    hp=[p for n_,p in m.named_parameters() if n_.startswith('fc')]; bp=[p for n_,p in m.named_parameters() if not n_.startswith('fc')]
    opt=torch.optim.AdamW([{'params':bp,'lr':3e-4},{'params':hp,'lr':3e-4}],weight_decay=0.05)
    sch=torch.optim.lr_scheduler.OneCycleLR(opt,3e-4,total_steps=EP*nb,pct_start=0.1)
    trg=torch.tensor(tr,device=dev); teg=torch.tensor(te,device=dev)
    for ep in range(EP):
        m.train(); perm=trg[torch.randperm(len(tr),device=dev)]
        for b in range(nb):
            ii=perm[b*bs:(b+1)*bs]
            xb=aug(Xg[ii].float()); yb=yt[ii]
            with torch.autocast('cuda',dtype=torch.bfloat16):
                o_=m(xb).float(); loss=F.binary_cross_entropy_with_logits(o_[:,0],yb)
            opt.zero_grad(set_to_none=True); loss.backward(); opt.step(); sch.step()
    p=tta(m,Xg[teg]); yq=y[te].astype(int)
    correct=int(((p>0.5).astype(int)==yq).sum())
    # AUC by rank
    from sklearn.metrics import roc_auc_score
    auc=float(roc_auc_score(yq,p))
    res=dict(draw=draw,ref='GoogLeNet wide single seed (q_models9 recipe; trained on HH19 only)',seed=seed,
             correct=correct,n=300,acc=correct/300,auc=auc,pass_=bool(correct>=171),secs=round(time.time()-t,1))
    json.dump(res,open(f'{OUT}/draw{draw}_gnetwide.json','w'),indent=1)
    np.savez(f'{OUT}/draw{draw}_gnetwide_scores.npz',p=p,te=te,y=yq,query_eggs=qe)
    print(json.dumps(res),flush=True)

if __name__=='__main__':
    draws=[int(x) for x in sys.argv[1:]] or [0,1,2,3,4]
    for d in draws:
        try: train_eval(d)
        except Exception as e:
            import traceback; traceback.print_exc(); print('FAILED draw',d,flush=True)
    print('ALLDONE parent gnet ref',flush=True)
