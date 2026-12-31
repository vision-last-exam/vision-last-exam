import collections,json,random,zipfile
from pathlib import Path
from PIL import Image
import numpy as np
def generate():
 s=json.load(open('samples.json'));z=zipfile.ZipFile('annot.zip' if Path('annot.zip').exists()else 'DDD_annotations.zip')
 a=[];imgs={};r=random.Random(274)
 for i,n in enumerate(['095','096'],1):
  j=json.loads(z.read(f'annotations/papyrus_annotations/{n}_C2082+ vs {i}.json'))
  src=next(Path('.').glob(n+'*.jpg'));im=Image.open(src)
  assert im.size==(j['imageWidth'],j['imageHeight'])
  imgs[f'{i}.jpg']=im.convert('L')
  lab={}
  for q in j['shapes']:
   b=np.array(q['points']);lab.setdefault(tuple(b.min(0).astype(int)),[]).append((q['label'],*np.ceil(b.max(0)).astype(int).tolist()))
  for v in s.values():
   if v['document_number']!=n or v['preservation_code']!=1 or not v['class_label'].isdigit(): continue
   u,w=v['x-pos'],v['y-pos'];k=v['class_label']
   m=[t for t in lab[u,w]if t[0]==k];assert len(m)==1
   a.append((i,u,w,m[0][1],m[0][2],int(k)))
 r.shuffle(a);keys=sorted(set(v[-1]for v in a));samples=[next(v for v in a if v[-1]==k)for k in keys]
 q=[v for v in a if v not in samples];assert len(q)+len(keys)==190
 return imgs,samples,q,{'balance':[sum((1 if v[0]==2 else -1)for v in q if v[-1]==k)for k in keys]}
if __name__=='__main__':print(generate()[-1])
