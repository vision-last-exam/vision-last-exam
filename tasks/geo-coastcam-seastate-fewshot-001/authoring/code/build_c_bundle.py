# Build private diagnostic harder-variant bundle and provenance; no outcome-dependent operations.
import os, hashlib, json, pandas as pd, numpy as np
from PIL import Image, ImageDraw, ImageFont
BASE='/tmp/hshen14_vle_coastcam/variant_c'; OUT='/home/hshen14/claude_outbox/2026-12-27_coastcam_vle_variant_c/pilot/blind'
os.makedirs(OUT+'/exemplars',exist_ok=True); os.makedirs(OUT+'/queries',exist_ok=True)
s=pd.read_csv(BASE+'/selection_all.csv')
def sha_file(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()
for _,r in s.iterrows():
 src=os.path.join(BASE,'src',r.image); dst=os.path.join(OUT,r.bundle_rel)
 im=Image.open(src).convert('RGB'); w,h=im.size; t=int(round(32*h/1536)); b=int(round(40*h/1536))
 im=im.crop((0,t,w,h-b)); nh=int(round(im.height*1024/im.width)); im=im.resize((1024,nh),Image.Resampling.LANCZOS)
 im.save(dst,'JPEG',quality=88,optimize=True,progressive=False)
 s.loc[s.item_id==r.item_id,'src_size']=f'{w}x{h}'; s.loc[s.item_id==r.item_id,'src_sha256']=sha_file(src); s.loc[s.item_id==r.item_id,'bundle_sha256']=sha_file(dst)
s.to_csv(BASE+'/answer_key_and_provenance.csv',index=False)
# contact sheets for mandatory pre-reader privacy/quality inspection
def sheet(items,path,cols=4,tw=480,th=344):
 rows=(len(items)+cols-1)//cols; pad=30; W=cols*tw; H=rows*(th+pad)
 canvas=Image.new('RGB',(W,H),'white'); d=ImageDraw.Draw(canvas)
 try: font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',20)
 except: font=ImageFont.load_default()
 for k,(_,r) in enumerate(items.iterrows()):
  im=Image.open(os.path.join(OUT,r.bundle_rel)).convert('RGB'); im.thumbnail((tw,th),Image.Resampling.LANCZOS)
  x=(k%cols)*tw+(tw-im.width)//2; y=(k//cols)*(th+pad)+pad+(th-im.height)//2; canvas.paste(im,(x,y))
  d.text(((k%cols)*tw+4,(k//cols)*(th+pad)+4),str(r.item_id)+'  '+str(r.cls),fill='black',font=font)
 canvas.save(path,'JPEG',quality=88,optimize=True)
Q=s[s.role=='query'].reset_index(drop=True); E=s[s.role=='exemplar'].reset_index(drop=True)
sheet(Q.iloc[:12],BASE+'/queries_sheet_1.jpg'); sheet(Q.iloc[12:],BASE+'/queries_sheet_2.jpg'); sheet(E,BASE+'/exemplars_sheet.jpg',cols=3,tw=480,th=344)
print(json.dumps({'rows':len(s),'query_n':len(Q),'exemplar_n':len(E),'class_counts':Q.cls.value_counts().to_dict(),'bundle_files':sum(len(fs) for _,_,fs in os.walk(OUT)),'provenance_sha':sha_file(BASE+'/answer_key_and_provenance.csv')},indent=1))
print(Q[['item_id','cls','hs_m','date_utc']].to_string(index=False))
