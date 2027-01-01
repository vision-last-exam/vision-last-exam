"""Author-only renderer calibration experiment, not a blind solver."""
from pathlib import Path
import subprocess,json
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parent
TASK=ROOT.parents[1]
a=np.array(Image.open(TASK/'authoring/clean_originals/chat_04_clean.png').convert('RGB'))[1258+38:1258+78,110+40:110+380]
mask=1-a.mean(2)/255
ys,xs=np.where(mask>.4); target=mask[ys.min():ys.max()+1,xs.min():xs.max()+1]
results=[]
for font in ['system','Arial','Helvetica','Helvetica Neue']:
 for size in range(32,41):
  f=ROOT/'trial.png';subprocess.run([str(ROOT/'render'),str(f),'Terminal 2 Gate B14',font,str(size)],check=True)
  m=1-np.array(Image.open(f).convert('RGB')).mean(2)/255
  yy,xx=np.where(m>.4); m=m[yy.min():yy.max()+1,xx.min():xx.max()+1]
  h=max(len(m),len(target));w=max(m.shape[1],target.shape[1]);x=np.zeros((h,w));y=x.copy();x[:len(m),:m.shape[1]]=m;y[:len(target),:target.shape[1]]=target
  results.append(dict(font=font,size=size,ink_shape=list(m.shape),mae=float(abs(x-y).mean())))
results.sort(key=lambda z:z['mae'])
(ROOT/'font_fit.json').write_text(json.dumps(dict(scope='AUTHOR ONLY; uses clean target and GT text; no inverse proof',target_ink_shape=list(target.shape),results=results),indent=2))
print(json.dumps(results[:8],indent=2))
