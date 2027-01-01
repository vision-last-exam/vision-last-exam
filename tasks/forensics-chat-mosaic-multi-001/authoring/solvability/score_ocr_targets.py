"""Author-side ROI cross-check of saved offline OCR observations, not a solver."""
from pathlib import Path
from PIL import Image
import json
root=Path(__file__).resolve().parent;task=root.parents[1]
params=json.loads((task/'authoring/generation_params.json').read_text())['expected'];results=[]
for i,(name,p) in enumerate(params.items(),1):
 w,h=Image.open(task/'environment/assets'/name).size;left,top,right,bottom=p['target_bbox'];hits=[]
 for row in json.loads((root/f'ocr{i:02}.json').read_text()):
  x,y,bw,bh=row['bbox'];x0,x1=x*w,(x+bw)*w;y0,y1=(1-y-bh)*h,(1-y)*h
  if min(right,x1)>max(left,x0) and min(bottom,y1)>max(top,y0):hits.append(row)
 results.append({'image':Path(name).stem,'target_overlapping_ocr':hits})
result={'scope':'asset-only offline Apple Vision OCR; not blind because agent already read GT, but executable reads only passed JPEG','results':results}
(root/'ocr_target_results.json').write_text(json.dumps(result,indent=2)+'\n')
print('Target bubbles with OCR hits:',sum(bool(r['target_overlapping_ocr']) for r in results))
