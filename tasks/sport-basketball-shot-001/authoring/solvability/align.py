from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np,csv,json
p=Path(__file__).parent;rows=list(csv.DictReader(open(p/'timestamps.csv')));starts=[.6006,2.3857166667,4.15415,5.9392666667,7.7243833333,9.7097]
res=[];sheet=Image.new('RGB',(1200,900),'white');d=ImageDraw.Draw(sheet)
for si,start in enumerate(starts):
 scores=[]
 for j in [4,10,18]:
  full=np.array(Image.open(p/f'full_frames/shot_{si+1:02d}_{j:03d}.png').resize((480,270))).astype(float)
  # Search local input frames around expected concat time; choose minimum RGB MAE.
  cand=[]
  for row in rows:
   t=float(row['actual'])
   if abs(t-(start+j/20))>.06:continue
   a=np.array(Image.open(p/f"input_frames/{int(row['index']):04d}.png").resize((480,270))).astype(float)
   cand.append((float(np.abs(a-full).mean()),t))
  score,t=min(cand);scores.append({'full_requested_sec':j/20,'input_matched_actual_sec':t,'rgb_MAE_0_255':score})
 res.append({'shot':si+1,'matches':scores})
 for col,j in enumerate(range(30,46,2)):
  im=Image.open(p/f'full_frames/shot_{si+1:02d}_{j:03d}.png').resize((480,270))
  rx,ry=[(285,124),(218,145),(285,124),(260,97),(262,176),(263,176)][si]
  im=im.crop((rx-50,ry-70,rx+50,ry+30)).resize((150,150));sheet.paste(im,(col*150,si*150));d.text((col*150+2,si*150+2),f'{si+1} full {j/20:.2f}s',fill='yellow')
json.dump(res,open(p/'alignment.json','w'),indent=2);print(json.dumps(res,indent=2));sheet.save(p/'outcome_contact_sheet.jpg')
