"""Compile a mark-to-base index directly from ALTO and graphematic text."""
from pathlib import Path as P
import sys,shutil,json,xml.etree.ElementTree as E
from PIL import Image
out=P(sys.argv[1]);out.mkdir(exist_ok=True,parents=True)
src=P(sys.argv[2]) if len(sys.argv)>2 else P(__file__).resolve().parent
if not (src/'10.xml').exists():src=src/'sample'
pages=[('10','A',(470,2600,3670,3480),[12,13,14,15]),('12','B',(455,613,3630,1350),[0,1,2,3])]
strokes={'ꝑ':'p','ꝙ':'q','ł':'l','ẜ':'s'}
marks={'̃':'M','̾':'M','᷑':'M','ͣ':'V','ͥ':'V','ͧ':'V','ͦ':'V','ͤ':'V','⁊':'E','ꝯ':'C','ꝰ':'U','':'D','ꝵ':'R'}
def compile_line(t):
 s='';events=[]
 for c in t.lower():
  if c in strokes:s+=strokes[c];events.append([len(s),'S'])
  elif c in marks:events.append([len(s),marks[c]])
  elif c.isascii() and c.isalnum():s+=c.replace('j','i').replace('v','u')
  else:assert c in ' .,:',repr(c)
 return s,events
def context(s,k,c):
 return ('__'+s[:k])[-2:]+c+(s[k:]+'__')[:2]
gt=[];allowed=[];info=[];prompts=[]
for page,name,(l,t,r,b),indices in pages:
 img=out/(name+'.jpg')
 if (src/img.name).exists():shutil.copyfile(src/img.name,img)
 else:
  im=Image.open(src/(page+'.jpg'));assert im.size==(4100,5382)
  im=im.crop((l,t,r,b)).convert('L');im.info.clear();im.save(img,quality=76,optimize=True)
 assert Image.open(img).size==(r-l,b-t) and not Image.open(img).getexif()
 root=E.parse(src/(page+'.xml'));lines=root.findall('.//{*}TextLine')
 assert root.find('.//{*}fileName').text==f'6025_00{page}-0.jpg'
 txt=(src/(page+'.txt')).read_text().splitlines()
 for i in indices:
  row=lines[i];text=row.find('{*}String').get('CONTENT');assert text==txt[i]
  key,marks_here=compile_line(text);gt.append([context(key,k,c) for k,c in marks_here])
  allowed.append([[context(key,a,c) for a in range(max(0,k-1),min(len(key),k+1)+1)] if c in 'MV' else [context(key,k,c)] for k,c in marks_here])
  a=list(map(int,row.get('BASELINE').split()))
  x1,y1,x2,y2=a[0]-l,a[1]-t,a[-2]-l,a[-1]-t
  assert 0<x1<x2<r-l and 0<min(y1,y2)<=max(y1,y2)<b-t
  prompts.append(f'{len(gt)}. {name} ({x1},{y1}) to ({x2},{y2})')
  info.append(f"|{len(gt)}|{page}|{i+1}|{row.get('ID')}|{text}|{key}|"+' '.join(gt[-1])+'|')
N=sum(map(len,gt));budget=(N*34)//100
print(N,budget,gt)
(out/'gt.json').write_text(json.dumps(gt))
(out/'meta.json').write_text(json.dumps(dict(title='Restore a medieval concordance of signs in context',slug='comm-scribal-context-001',source_platform='CREMMA Medii Aevi / OPenn',source_id='Phi_10a135-6025-0010-0012-2925259',source_license='CC-BY-4.0 annotations / PDM-1.0 images',capability='I. Micro-Perception',rule='Restore the ordered sign contexts on eight lines. Weighted edit cost may not exceed 17 percent of the reference count.')))
(out/'instruction.md').write_text("""Restore the abbreviation concordance of two medieval Latin manuscript excerpts. For every abbreviation sign in each requested line, recover the sign type and its local written context. A concordance entry is five ASCII characters long, two base letters before the sign, a single uppercase code for the sign, then two base letters after it.

Read the underlying letters in lowercase, joining across words and punctuation within a line. Keep the base letter of a struck or hooked letter. Treat long s as s, i and j as i, u and v as u. Resolve ordinary ligatures to their component letters. Exclude spaces, punctuation, all abbreviation marks, superscripts and standalone shorthand from the base letters. Never expand an abbreviation or modernize spelling. The visible writing, including odd spellings, controls.

Insert a sign immediately after its host base letter, or where it occurs between letters for an independent sign. Ignore all other signs when taking the two base letters to either side. Use underscores to pad missing letters only at the line boundaries. For instance a hypothetical line 'aꝑte ⁊ ro' has base letters 'aptero'. Its entries in order are "apSte" and "teEro". An independent con sign at the start before 'ab' would give "__Cab". When a marked base also has a superscript, record the stroke first, then the superscript. Record two struck letters even if the pen stroke is shared.

Sign codes
- S — abbreviation stroke or attached hook on p, q, l or s (ꝑ, ꝙ, ł or ẜ). Count a q with the attached sweeping right loop. Exclude normal descenders, ascenders and ordinary long s.
- M — horizontal abbreviation bar or r-like raised curl. Count one for a continuous abbreviation mark spanning several letters. Exclude ordinary i ticks and decoration.
- V — superscript vowel. A raised a can look like two small strokes or a little wave, distinct from a plain overbar.
- E — Tironian et, an independent 7-shaped sign ⁊.
- C — independent 9-shaped con sign ꝯ on the writing line.
- U — raised 9-shaped us sign ꝰ at a word end.
- D — baseline or descending 3-shaped abbreviation tail, for example after b or s.
- R — 2-like rum ending ꝵ with a long stroke across its tail.

For floating M or V marks, the same context taken one base position to the left or right of the reference attachment is also accepted. Index the entire line identified by the approximate baseline endpoints below. Coordinates are original pixels in A.jpg and B.jpg, measured rightward and downward from the upper left. Ignore other lines, including stray ascenders or descenders.

Write /workspace/answer.json as a JSON array of eight arrays in the order given. Each line must have 1 to 30 five-character entries in reading order. The score uses minimum-cost sequence alignment separately per line. A missing entry, an extra entry or a wrong code costs 1. For the correct code, a single incorrect context character costs 0.5 and two or more cost 1. The total cost must not exceed 17 percent of the reference entry count.

"""+'\n'.join(prompts))
(out/'judge.py').write_text('allowed='+repr(allowed)+'''
def distance(x,y):
 d=[2*j for j in range(len(y)+1)]
 for i,p in enumerate(x,1):
  w=[2*i]
  for j,variants in enumerate(y,1):
   cost=2
   for q in variants:
    if p[2]==q[2]:cost=min(cost,sum(u!=v for u,v in zip(p,q)))
   w.append(min(d[j]+2,w[-1]+2,d[j-1]+cost))
  d=w
 return d[-1]
def judge(answer,gt):
 if type(answer)!=list or len(answer)!=8:return False
 for row in answer:
  if type(row)!=list or not 1<=len(row)<=30:return False
  for p in row:
   if type(p)!=str or len(p)!=5 or p[2] not in 'SMVECUDR':return False
   if any(c not in 'abcdefghijklmnopqrstuvwxyz_' for c in p[:2]+p[3:]):return False
   if p[1]=='_' and p[0]!='_' or p[3]=='_' and p[4]!='_':return False
 return sum(distance(a,y) for a,y in zip(answer,allowed))*100<=34*sum(map(len,gt))
''')
(out/'notes.md').write_text("""# 缩写上下文索引

图 A 是 6025_0010-0 的 (470,2600,3670,3480) 区域，图 B 是 6025_0012-0 的 (455,613,3630,1350) 区域，右下不含。八行均在 ALTO 和随附 TXT 中逐字对勘，来自同一学术发布。每行建立未展开的底字串，记录标记位置。M 对应 U+0303、U+033E。V 为上标元音。D 为 U+F1AC。剩余类别对应题面字形。每条截取左右各两个底字母，行界补下划线。M 和 V 接受左右各一位的附着位置。不同标记不占字母位置。看不清的字母若只影响一个上下文字符，计半个错误。

|序|页|原行序|行 ID|学术转写|底字串|索引|
|---|---|---|---|---|---|---|
"""+'\n'.join(info)+f'\n\n共 {N} 组。以半分为单位，允许的最高代价为 {budget/2}。')
