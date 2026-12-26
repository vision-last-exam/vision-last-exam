
import hashlib,json,sys,random
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
import argparse
pa=argparse.ArgumentParser();pa.add_argument('--source-dir',type=Path,required=True);pa.add_argument('--task',type=Path,required=True);args=pa.parse_args()
D=args.source_dir
T=args.task;A=T/'environment/assets';P=T/'authoring/provenance';G=T/'tests'
for p in [A,P,G]:p.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(T/'solution'))
from propagate import flows,predict_votes,major,labels_at,METHODS
S=args.source_dir
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
rawfile=S/'train-input.tif';labfile=S/'train-labels.tif'
assert sha(rawfile)=='7a933c81c882bc111f7098953a6e1d9061c88ea36bcad2c11dbddd95d961af7b'
assert sha(labfile)=='589a18386dd759d0dbf81d3d0d76a0b59a2bcf5c3b55f0ca96c5eda6839194d0'
def crop(file,z0,y0,x0):
    im=Image.open(file);out=[]
    for z in range(z0,z0+19):
        im.seek(z);out.append(np.asarray(im.copy())[y0:y0+320,x0:x0+320])
    return np.stack(out)
rng=np.random.default_rng(20262501)
manifest={'schema':1,'section_spacing_nm':30,'pixel_spacing_nm':6,'groups':[],'query_pairs':[]}
gt={'queries':{},'relations':{}}
ledger={'source_train_raw_sha256':sha(rawfile),'source_train_labels_sha256':sha(labfile),'groups':[],'queries':{}}
allqs={}
for group,(z0,y0,x0) in enumerate([(12,100,100),(30,350,350),(58,600,550)]):
    gid=f'field-{group+1}'
    (A/gid).mkdir(exist_ok=True);raw=crop(rawfile,z0,y0,x0);lab=crop(labfile,z0,y0,x0)
    fs=flows(raw);maps=[]
    for side,z in [('start',0),('end',18)]:
        vals=np.unique(lab[z]);vals=vals[vals!=0];rnd=rng.choice(np.arange(1000,65000),len(vals),replace=False)
        mapping={int(a):int(b) for a,b in zip(vals,rnd)};mask=np.zeros(lab[z].shape,np.uint16)
        for k,v in mapping.items():mask[lab[z]==k]=v
        Image.fromarray(mask).save(A/gid/f'{side}-labels.png');maps.append(mapping)
    paths=[]
    for z,a in enumerate(raw):
        path=f'{gid}/section-{z:02d}.png';Image.fromarray(a.astype(np.uint8)).save(A/path);paths.append(path)
    rows=[];used=set();tracker=[];single=np.zeros((len(METHODS),2),int)
    # Source-independent predetermined depth grid; selection by physical interior
    # margin, nontrivial baseline, and independent visual propagation agreement.
    for z in (3,6,9,12,15):
        m=lab[z];edge=np.zeros_like(m,bool)
        edge[1:]|=m[1:]!=m[:-1];edge[:-1]|=m[1:]!=m[:-1];edge[:,1:]|=m[:,1:]!=m[:,:-1];edge[:,:-1]|=m[:,1:]!=m[:,:-1]
        d=ndi.distance_transform_edt(~edge);ok=(d>=6)&(m>0);ok[:14]=False;ok[-14:]=False;ok[:,:14]=False;ok[:,-14:]=False
        ys,xs=np.nonzero(ok);coords=np.column_stack([xs,ys]);idx=rng.choice(len(coords),min(11000,len(coords)),replace=False);coords=coords[idx]
        truth=labels_at(m,coords)
        votes=predict_votes(fs,[(0,lab[0]),(18,lab[18])],z,coords)
        pred,conf=major(votes)
        present=np.isin(truth,np.unique(lab[0]))&np.isin(truth,np.unique(lab[18]))
        base0=labels_at(lab[0],coords)==truth;base1=labels_at(lab[18],coords)==truth
        good=present&(pred[0]==truth)&(pred[1]==truth)&(conf[0]>=3)&(conf[1]>=3)
        # Difficult, visible anatomical trajectories: vertical shortcut wrong
        # at an endpoint; at least one independent local method disagrees.
        hard=good&~(base0&base1)&((conf[0]<5)|(conf[1]<5))
        inds=np.flatnonzero(hard);print(gid,z,'eligible',len(inds),flush=True)
        # Select distinct physical neurites and spatially separated interior points;
        # prefer two-endpoint shortcut failures, then diversity, random tie-breaks.
        rng.shuffle(inds);inds=sorted(inds,key=lambda j:(int(base0[j])+int(base1[j]),int(conf[0,j])+int(conf[1,j]),int(truth[j]) in used))
        selected=[];labels=set()
        for j in inds:
            label=int(truth[j]);x,y=map(int,coords[j])
            if label in labels or any((x-a)**2+(y-b)**2<22**2 for a,b in selected):continue
            selected.append((x,y));labels.add(label);used.add(label)
            qid=rng.bytes(7).hex()
            row={'id':qid,'section':z,'xy':[x,y]};rows.append(row);allqs[qid]=(gid,label)
            gt['queries'][qid]={'start_id':maps[0][label],'end_id':maps[1][label]}
            ledger['queries'][qid]={'field':gid,'source_zyx':[z0+z,y0+y,x0+x],'source_label':label,'interior_distance_px':float(d[y,x]),'vertical_baseline_correct':[bool(base0[j]),bool(base1[j])],'propagation_agreement':[int(conf[0,j]),int(conf[1,j])]}
            single+=votes[:,:,j]==label
            tracker.append((z,x,y,label))
            if len(selected)==4:break
        if len(selected)!=4:raise RuntimeError(f'Not enough robust examples {gid}/{z}')
    print(gid,'single method correct counts',single.tolist(),flush=True)
    rng.shuffle(rows)
    manifest['groups'].append({'id':gid,'sections':paths,'start_anchor':f'{gid}/start-labels.png','end_anchor':f'{gid}/end-labels.png','queries':rows})
    ledger['groups'].append({'id':gid,'source_crop_zyx':[[z0,z0+19],[y0,y0+320],[x0,x0+320]],'start_label_remap':maps[0],'end_label_remap':maps[1]})
# Independently annotated topology relations between query landmarks.
pairs=[]
for gid in [g['id'] for g in manifest['groups']]:
    ids=[k for k,v in allqs.items() if v[0]==gid]
    for relation in (True,False):
        poss=[(a,b) for i,a in enumerate(ids) for b in ids[:i] if (allqs[a][1]==allqs[b][1])==relation]
        if not poss:raise RuntimeError('No positive/negative connectome query pairs')
        for j in rng.choice(len(poss),min(8,len(poss)),replace=False):
            a,b=poss[j];rid=rng.bytes(7).hex();pairs.append({'id':rid,'query_ids':[a,b]});gt['relations'][rid]=relation
rng.shuffle(pairs);manifest['query_pairs']=pairs
def write(p,v):p.write_text(json.dumps(v,indent=2)+'\n',encoding='utf-8')
write(A/'manifest.json',manifest);write(G/'gt.json',gt);write(P/'selection_ledger.json',ledger)
print('exported',len(gt['queries']),'landmarks and',len(gt['relations']),'topology pairs')
