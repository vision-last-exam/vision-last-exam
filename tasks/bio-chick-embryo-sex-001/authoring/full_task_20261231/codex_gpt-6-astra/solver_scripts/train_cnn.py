import os, json, time, argparse, random, copy
os.environ.setdefault('OMP_NUM_THREADS','6')
import numpy as np
import cv2
import torch
from torch import nn
from torch.nn import functional as F
from sklearn.model_selection import StratifiedKFold
from sklearn.metrics import roc_auc_score,accuracy_score
cv2.setNumThreads(1)
torch.set_num_threads(6)
parser=argparse.ArgumentParser();parser.add_argument('--epochs',type=int,default=45);parser.add_argument('--folds',type=int,default=3);parser.add_argument('--seed',type=int,default=123);args=parser.parse_args()
np.random.seed(args.seed);torch.manual_seed(args.seed);random.seed(args.seed)
meta=json.load(open('metadata.json'));ims=np.load('images128.npy')
eggs=sorted(set(m['egg'] for m in meta));ei={e:i for i,e in enumerate(eggs)}
y=np.array([next(m['label'] for m in meta if m['egg']==e) for e in eggs]);groups=np.array([next(m['group'] for m in meta if m['egg']==e) for e in eggs])
frames={}
for i,m in enumerate(meta):frames.setdefault((m['egg'],m['stage'],m['serial']),{})[m['view']]=i
X=[];eidx=[];stage=[]
for (e,s,n),v in frames.items():
 a=np.array([cv2.resize(ims[v[w]],(96,96),interpolation=cv2.INTER_AREA) for w in ['heart','wide']],dtype=np.float32)
 hp=a-np.array([cv2.GaussianBlur(z,(0,0),4) for z in a])
 a=np.concatenate([a/64,hp/12],axis=0)
 X.append(a);eidx.append(ei[e]);stage.append(int(s=='HH25'))
X=torch.tensor(np.array(X));eidx=np.array(eidx);stage=torch.tensor(stage,dtype=torch.float32).view(-1,1)
eggframes={i:np.flatnonzero(eidx==i) for i in range(len(eggs))}
trids=np.flatnonzero(y>=0);qids=np.flatnonzero(y<0)
class Block(nn.Module):
 def __init__(self,a,b):
  super().__init__();self.body=nn.Sequential(nn.Conv2d(a,b,3,stride=2,padding=1,bias=False),nn.BatchNorm2d(b),nn.SiLU(),nn.Conv2d(b,b,3,padding=1,bias=False),nn.BatchNorm2d(b),nn.SiLU())
 def forward(self,x):return self.body(x)
class Net(nn.Module):
 def __init__(self):
  super().__init__();self.body=nn.Sequential(Block(4,16),Block(16,24),Block(24,40),Block(40,64));self.fc=nn.Sequential(nn.Linear(64*3+1,64),nn.SiLU(),nn.Dropout(.3),nn.Linear(64,1))
 def forward(self,x,s):
  z=self.body(x);v=torch.cat([z.mean((2,3)),z.std((2,3)),z.amax((2,3)),s],dim=1)
  return self.fc(v).squeeze(1)
def predict(model,ids):
 model.eval();ii=np.flatnonzero(np.isin(eidx,ids));out=[]
 with torch.no_grad():
  for b in range(0,len(ii),96):
   k=ii[b:b+96];xx=X[k];pp=[]
   for aug in range(2):
    xa=xx if aug==0 else xx.flip(-1).transpose(-1,-2)
    pp.append(model(xa,stage[k]).numpy())
   out.extend(np.mean(pp,axis=0))
 out=np.array(out);p=np.array([out[eidx[ii]==j].mean() for j in ids])
 return p

def augment(x):
 n=len(x);ang=torch.rand(n)*6.283;sc=.9+torch.rand(n)*.2
 flip=torch.where(torch.rand(n)>.5,1.,-1.)
 theta=torch.zeros(n,2,3);theta[:,0,0]=ang.cos()*sc*flip;theta[:,0,1]=-ang.sin()*sc;theta[:,1,0]=ang.sin()*sc*flip;theta[:,1,1]=ang.cos()*sc;theta[:,:,2]=(torch.rand(n,2)-.5)*.08
 return F.grid_sample(x,F.affine_grid(theta,x.size(),align_corners=False),align_corners=False,padding_mode='zeros')
allrecords=[]
for fold,(it,iv) in enumerate(StratifiedKFold(args.folds,shuffle=True,random_state=args.seed).split(trids,y[trids])):
 ti=trids[it];vi=trids[iv];model=Net();opt=torch.optim.AdamW(model.parameters(),lr=.002,weight_decay=.02)
 sch=torch.optim.lr_scheduler.CosineAnnealingLR(opt,T_max=args.epochs,eta_min=.00005)
 records=[];start=time.time()
 for epoch in range(1,args.epochs+1):
  model.train();inds=np.array([np.random.choice(eggframes[k]) for k in ti]);np.random.shuffle(inds);losses=[]
  for b in range(0,len(inds),32):
   k=inds[b:b+32];xx=augment(X[k]);target=torch.tensor(y[eidx[k]],dtype=torch.float32)
   opt.zero_grad();output=model(xx,stage[k]);loss=F.binary_cross_entropy_with_logits(output,target);loss.backward();opt.step();losses.append(loss.item())
  sch.step()
  if epoch%3==0 or epoch==1:
   pv=predict(model,vi);pq=predict(model,qids);auc=roc_auc_score(y[vi],pv)
   diffs={f'pair_{i}':float(pq[groups[qids]==f'pair_{i}/A'].mean()-pq[groups[qids]==f'pair_{i}/B'].mean()) for i in range(1,6)}
   print('fold',fold,'epoch',epoch,'loss',round(float(np.mean(losses)),4),'auc',round(auc,4),'A-B', {k:round(v,3) for k,v in diffs.items()},'sec',round(time.time()-start,1),flush=True)
   records.append(dict(epoch=epoch,auc=auc,val_ids=vi.tolist(),val_logits=pv.tolist(),query_logits=pq.tolist(),diffs=diffs))
   json.dump(dict(eggs=eggs,groups=groups.tolist(),y=y.tolist(),query_ids=qids.tolist(),folds=allrecords+[records]),open(f'cnn_results_{args.seed}.json','w'))
 allrecords.append(records)
 torch.save(model.state_dict(),f'cnn_{args.seed}_fold{fold}.pt')
print('DONE',flush=True)
