"""AUTHOR-ONLY distinguishability test using GT and hidden clean glyphs.
Not a reconstruction and not a uniqueness proof over text/renderers.
"""
from pathlib import Path
import json,importlib.util
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parent; TASK=ROOT.parents[1]
spec=importlib.util.spec_from_file_location('audit',TASK/'authoring/audit_assets.py'); audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit)
p=json.loads((TASK/'authoring/generation_params.json').read_text())['expected']; gt=json.loads((TASK/'tests/gt.json').read_text())['answers']; records=[]
for name in ['chat_01','chat_02','chat_05','chat_06']:
 c=p[name+'.jpg'];x,y,r,b=c['target_bbox']; clean=np.array(Image.open(TASK/f'authoring/clean_originals/{name}_clean.png').convert('RGB'))[y:b,x:r].copy();obs=np.array(Image.open(TASK/f'environment/assets/{name}.jpg').convert('RGB'))[y:b,x:r].astype(float)
 truth=gt[name]; chars=list(truth); tiles={ch:clean[38:79,44+34*i:78+34*i].copy() for i,ch in enumerate(chars)}
 tiles['<blank cell>']=np.broadcast_to(clean[35,35],(41,34,3)).copy()
 baseline=audit.block_average(clean,11,c['offset']); baseline_error=np.abs(baseline.astype(float)-obs)
 for i,ch in enumerate(chars):
  alternatives=[]
  # common evaluation window covers all grid blocks touched by this cell.
  left=max(0,44+34*i-11);right=min(clean.shape[1],78+34*i+11);window=np.s_[27:90,left:right]
  base=float(baseline_error[window].mean())
  for other,tile in tiles.items():
   if other==ch:continue
   altered=clean.copy();altered[38:79,44+34*i:78+34*i]=tile
   pred=audit.block_average(altered,11,c['offset']);err=float(np.abs(pred.astype(float)-obs)[window].mean())
   alternatives.append(dict(candidate=other,mae=err,delta_mae=err-base))
  alternatives.sort(key=lambda z:z['mae']);records.append(dict(image=name,position=i,reference_character=ch,baseline_local_mae=base,alternatives=alternatives))
result=dict(scope='AUTHOR ONLY: GT-labelled glyphs cropped from hidden clean originals, fixed supplied geometry; NOT blind recovery or unrestricted uniqueness',assumptions=['34px CJK advance; tile x=44+34*i, y=38:79','fixed clean background and all other pixels','replacement alphabet restricted to characters already in the same hidden message plus one blank cell','raw block average residual; original JPEG encoder not calibrated'],tested_positions=len(records),tested_alternatives=sum(len(r['alternatives']) for r in records),positions_reference_better_than_all_tested=sum(r['alternatives'][0]['delta_mae']>0 for r in records),minimum_margin=min(r['alternatives'][0]['delta_mae'] for r in records),records=records)
(ROOT/'controlled_substitutions.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print({k:v for k,v in result.items() if k!='records'})
