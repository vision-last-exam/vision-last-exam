from pathlib import Path
import csv,json,time
import numpy as np
import cv2
cv2.setNumThreads(1)
labels={r['egg_id']:int(r['sex']=='female') for r in csv.DictReader(open('reference/labels.csv'))}
paths=sorted(str(p) for p in Path('reference/images').glob('*.jpg'))+sorted(str(p) for p in Path('query').glob('*/*/*.jpg'))
images=[];meta=[]
for p in paths:
 name=Path(p).stem
 egg,stage,serial,view=name.split('_')
 images.append(cv2.resize(cv2.imread(p,0),(128,128),interpolation=cv2.INTER_AREA))
 group='/'.join(Path(p).parts[1:3]) if p.startswith('query') else 'reference'
 meta.append(dict(path=p,egg=egg,stage=stage,serial=int(serial),view=view,label=labels.get(egg,-1),group=group))
np.save('images128.npy',np.array(images))
json.dump(meta,open('metadata.json','w'))
print('Saved',len(images),'images')
