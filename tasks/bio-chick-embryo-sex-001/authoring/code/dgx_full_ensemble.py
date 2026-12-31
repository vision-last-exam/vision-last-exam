"""DGX full-data both-day GoogLeNet ensemble on frozen V2 query draws.
Trains on ALL released images (main+lowq, all real_ids; both stages) of non-query eggs.
Scores all images of query eggs; per-egg score = mean logit over all its images (both-day) or HH19-only.
Outputs per run: out_full/{view}_s{seed}_d{draw}.npz/.json + results.jsonl.
Usage: python dgx_full_ensemble.py wide:0,heart:0,wide:1,... [optional draws 0,1,2,3,4]"""
import os, sys, json, time, math, glob
import numpy as np, torch, torch.nn as nn, torch.nn.functional as F, torchvision
from scipy.stats import rankdata
BASE='/home/antares/sexing_vle_sprint'; OUT=BASE+'/out_full'; os.makedirs(OUT,exist_ok=True)
torch.set_num_threads(8); dev='cuda:0'
def auc_score(y,p):
    y=np.asarray(y); p=np.asarray(p); r=rankdata(p); n1=(y==1).sum(); n0=len(y)-n1
    return float((r[y==1].sum()-n1*(n1+1)/2)/(n1*n0))
meta=np.load(BASE+'/prep/meta.npz',allow_pickle=True)
egg=meta['egg']; y=meta['y'].astype(np.float32); stage=meta['stage']; sub=meta['sub']; img=meta['img']
Xall={'wide':np.load(BASE+'/prep/Xw.npy',mmap_mode='r'),'heart':np.load(BASE+'/prep/Xh.npy',mmap_mode='r')}
lg=lambda p: np.log(np.clip(p,1e-4,1-1e-4)/np.clip(1-p,1e-4,1-1e-4))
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

def train_one(view, seed, draw, EP=30):
    Xd=Xall[view]; Xg=torch.from_numpy(np.asarray(Xd))[:,None].to(dev); yt=torch.tensor(y,device=dev)
    dj=json.load(open(f'{BASE}/outbox_1227/analysis/v2/draw{draw}_nq150.json'))
    qe=np.array(dj['R']['query_eggs'],dtype=int); qy=np.array(dj['R']['query_y'],dtype=int)
    qset=set(int(e) for e in qe)
    tr=np.array([i for i in range(len(egg)) if int(egg[i]) not in qset])
    te=np.array([i for i in range(len(egg)) if int(egg[i]) in qset])
    # order query eggs by qe
    assert len(qe)==300 and len(set(qe.tolist()))==300
    qeggs_u=qe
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
        if ep in (0,29): print(view,seed,draw,'epoch',ep,round(time.time()-t,1),flush=True)
    teg=torch.tensor(te,device=dev); p=tta(m,Xg[teg]); 
    # per-image probabilities -> per-egg mean logit for all images (bothday) and HH19-only
    s_all=np.full(len(qeggs_u),np.nan,np.float64); s_19=np.full(len(qeggs_u),np.nan,np.float64)
    pe={int(e):i for i,e in enumerate(qeggs_u)}
    tmpall=[[] for _ in qeggs_u]; tmp19=[[] for _ in qeggs_u]
    for j,i in enumerate(te):
        q=pe[int(egg[i])]; v=float(lg(p[j]))
        tmpall[q].append(v)
        if str(stage[i])=='HH19': tmp19[q].append(v)
    # qy from draw; verify y per egg equals qy
    yegg={int(egg[i]):int(y[i]) for i in te}
    assert all(yegg[int(e)]==int(yy) for e,yy in zip(qeggs_u,qy)), 'label mismatch with frozen draw'
    s_all=np.array([np.mean(v) if v else np.nan for v in tmpall]); s_19=np.array([np.mean(v) if v else np.nan for v in tmp19])
    acc_all=int(((s_all>0).astype(int)==qy).sum()); acc_19=int(((s_19>0).astype(int)==qy).sum())
    auc_all=auc_score(qy,s_all); auc_19=auc_score(qy,s_19)
    res=dict(view=view,seed=seed,draw=draw,n_train=int(len(tr)),n_test_img=int(len(te)),n_eggs=300,
             acc_bothdays=acc_all/300,correct_bothdays=acc_all,auc_bothdays=auc_all,
             acc_hh19=acc_19/300,correct_hh19=acc_19,auc_hh19=auc_19,secs=round(time.time()-t,1))
    json.dump(res,open(f'{OUT}/{view}_s{seed}_d{draw}.json','w'),indent=1)
    np.savez(f'{OUT}/{view}_s{seed}_d{draw}.npz',qeggs=qeggs_u,qy=qy,s_all=s_all,s_19=s_19,
             te=te,p=p,egg_te=egg[te],stage_te=stage[te])
    open(OUT+'/results.jsonl','a').write(json.dumps(res)+'\n')
    print(json.dumps(res),flush=True)

if __name__=='__main__':
    plan=sys.argv[1].split(',')
    draws=[int(x) for x in sys.argv[2].split(',')] if len(sys.argv)>2 else [0,1,2,3,4]
    for item in plan:
        view,seed=item.split(':'); seed=int(seed)
        for d in draws:
            try: train_one(view,seed,d)
            except Exception:
                import traceback; traceback.print_exc(); print('FAILED',item,d,flush=True)
    print('ALLDONE',flush=True)
