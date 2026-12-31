import sys,json,hashlib,shutil
from pathlib import Path as P
import numpy as np
from PIL import Image
o=P(sys.argv[1])
s=P(sys.argv[2])/'field/mineral' if len(sys.argv)>2 else P(__file__).parent/'source'
if (s/'img0').exists() or (s/'dataset_composition.csv').exists():
 import cv2,csv
 def get(k,path):return s/('img%d'%k) if (s/('img%d'%k)).exists() else s/path
 docs=list(csv.DictReader(get(0,'dataset_composition.csv').open(encoding='utf-8-sig')))
 out={};e={}
 for tag,i,m,rock,states in [('A',816,874,'Charnockite-2',[2,3,4,5]),('B',808,873,'Amphibolite-Schist-3',[4,5,8])]:
  files=[get(i+j,'val/image/%s_%d.jpg'%(rock,j+1)) for j in [0,1,3,5]]
  mask=get(m,'val/mask/%s_1.png'%rock)
  for j,f in enumerate(files):
   im=Image.open(f);assert im.size==(1280,1024)
   if not im.getexif():shutil.copyfile(f,o/(tag+str(j)+'.jpg'))
   else:Image.fromarray(np.array(im.convert('RGB'))).save(o/(tag+str(j)+'.png'))
  a=np.asarray(Image.open(mask));assert a.shape==(1024,1280)
  info=next(row for row in docs if row['Rock_Name']==rock)
  ratios=list(map(float,list(info.values())[-8:]))
  assert np.max(abs(np.bincount(a.ravel(),minlength=9)[1:]/a.size-ratios))<1e-6
  score=np.zeros_like(a);markers=np.zeros_like(a);rec=[]
  for v in states:
   pix=np.uint8(a==v)
   n,lab,prop,cent=cv2.connectedComponentsWithStats(pix)
   dist=cv2.distanceTransform(pix,cv2.DIST_L2,cv2.DIST_MASK_PRECISE)
   for r in range(1,n):
    if prop[r,-1]<850:continue
    inside=(lab==r)&(dist>=8)
    if inside[2::4,2::4].sum()<14:continue
    y,x=np.unravel_index(np.argmax(dist*(lab==r)),a.shape)
    y=int(np.clip(y,2,1021));x=int(np.clip(x,2,1277))
    markers[y-2:y+3,x-2:x+3]=v
    score[inside]=v
    rec.append([v,x,y,int(prop[r,-1])])
  assert (a[markers>0]==markers[markers>0]).all()
  score[cv2.distanceTransform(np.uint8(markers==0),cv2.DIST_L2,cv2.DIST_MASK_PRECISE)<14]=0
  b=score[2::4,2::4];assert sorted(np.unique(b))==[0]+states
  print(tag,np.bincount(b.ravel()),len(rec))
  Image.fromarray(markers).save(o/(tag+'_seeds.png'))
  out[tag]=[''.join(map(str,row)) for row in b]
  e[tag]=dict(rock=rock,files=[hashlib.sha256(f.read_bytes()).hexdigest()for f in [*files,mask]],seeds=rec)
 (o/'origin.json').write_text(json.dumps(e))
 (o/'gt.json').write_text(json.dumps(out))
else:
 for pat in ['*.png','*.jpg','origin.json','gt.json']:
  for p in s.glob(pat):shutil.copyfile(p,o/p.name)
(o/'meta.json').write_text(json.dumps(dict(title='Follow mineral phases across rotating polarized light',slug='geo-petrography-001',source_platform='Zenodo',source_id='21704195 Charnockite-2 and Amphibolite-Schist-3',source_license='CC-BY-4.0',capability='I. Micro-Perception',rule='Mean IoU at least 0.85 per field and at least 0.70 per mineral over scored interiors.')))
(o/'instruction.md').write_text("""Map the mineral phases of two real rock sections. Each field A or B has four registered photographs, numbered 0 for plane-polarized light and 1, 2, 3 for crossed polarizers at stage angles 0, 30, 60 degrees. The specimen has already been aligned. Different grains of the same phase can look different or go dark at different angles.

Each field has an aligned 8-bit grayscale PNG ending in _seeds. Nonzero values mark small squares inside known regions. Use 2 for pyroxene, 3 for plagioclase, 4 for alkali feldspar, 5 for quartz and 8 for hornblende. A has 2, 3, 4, 5 and B has 4, 5, 8. Zero in a seed image means unknown. Trace the extent of each marked phase. A continuous patch may contain several adjacent grains of the same mineral. Use texture, grain boundaries and changes across the four photographs.

Sample the map at image coordinates (4*c+2,4*r+2) where c and r start at zero in the upper left and increase right and down respectively. Give a phase for each sample or 0 for other or unsure. Only interiors of marked connected regions are scored. Every scored region has a seed in the same 8-connected phase component, but there can be unscored areas including small grains. Samples closer than 8 original pixels to a different reference label or closer than 14 pixels to a seed square are ignored. All distances are Euclidean between pixel centers.

Write /workspace/answer.json with keys A and B, each a list of 256 strings of 320 digits in row order using only that field's digits and 0. On scored samples, a 0 misses the correct phase. For each field compute each phase's intersection over union between the prediction and the reference, restricting both to the scored samples. Pass if each phase reaches 0.70 and the mean across the phases in each field reaches 0.85.""")
(o/'judge.py').write_text("""import numpy as np
def scores(a,g):
 if type(a)!=dict or set(a)!=set(g):return
 out={}
 for k,digits in [('A','2345'),('B','458')]:
  if type(a[k])!=list or len(a[k])!=256:return
  if any(type(z)!=str or len(z)!=320 or set(z)-set('0'+digits) for z in a[k]):return
  p,t=[np.frombuffer(''.join(q[k]).encode(),np.uint8) for q in (a,g)]
  out[k]=[]
  for c in digits.encode():
   m=(p==c)&(t!=48);r=t==c
   out[k].append(int((m&r).sum())/int((m|r).sum()))
 return out
def judge(answer,gt):
 s=scores(answer,gt)
 return s is not None and all(min(row)>=.70 and sum(row)>=.85*len(row)-1e-12 for row in s.values())
""")
(o/'notes.md').write_text("""Trace local boundaries while alternating the plane and crossed views. Start with the largest regions around seeds. Distinguish quartz and feldspar by local texture, twins, extinction across angles, and inclusions. Trace through grain contacts of the same phase, fill regions, and sample the resulting label image on the stated grid. The source provides a registered semantic map per field. A seed is placed near a maximum of the interior distance transform on each retained 8-connected component of at least 850 pixels and at least 14 interior samples. Only scored interiors are encoded in the reference. The complete-mask class fractions were cross-checked against the authors' metadata. Source SHA-256 values in order of the photographs and palette mask, plus [phase,x,y,area] by component, follow.\n"""+(o/'origin.json').read_text())
