"""Compute a paired handwritten Arabic concordance from RASAM 2."""
from pathlib import Path as P
import json,shutil,sys,unicodedata as U,xml.etree.ElementTree as E
from PIL import Image
out=P(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
src=P(sys.argv[2]) if len(sys.argv)>2 else P(__file__).resolve().parent
if not (src/'311387.xml').exists():src=src/'sample'
def norm(t):
 t=t.translate(str.maketrans('أإآؤئيىة','اااويييه'))
 return ''.join(x for x in U.normalize('NFD',t) if U.category(x).startswith('L') and x!='ـ')
def edit_distance_to_substring(s,t):
 v=[0]*(len(t)+1)
 for i,a in enumerate(s,1):
  w=[i]
  for j,b in enumerate(t,1):w.append(min(v[j]+1,w[-1]+1,v[j-1]+(a!=b)))
  v=w
 return min(v)
targets=['التناقض','بن عطية الوانشريسي','الفقهاء','عدول الصداق','احتمال','لا يتطرق إليها','رحمه الله','الطلاق','وفقني الله واياه','التوفيق','شهادة النساء','على البلوغ','البلوغ في','الى الحرة لا يجوز']
pages=[('A',311387,(545,158,2095,2708),(1550,2550)),('B',311388,(180,357,2600,4421),(1573,2642))]
gt=[[] for w in targets];evidence=[];queries=[]
for name,page,(l,t,r,b),size in pages:
 root=E.parse(src/f'{page}.xml')
 orig=root.find('.//{*}Page')
 (region,)=[w for w in root.findall('.//{*}TextRegion') if w.get('custom')=='structure {type:MainZone;}']
 lines=region.findall('{*}TextLine')
 assert len(lines)==35
 baselines=[int(w.find('{*}Baseline').get('points').split()[0].split(',')[1]) for w in lines]
 assert all(y<x for y,x in zip(baselines,baselines[1:]))
 for row in lines:
  for pt in row.find('{*}Coords').get('points').split():
   x,y=map(int,pt.split(','));assert l<=x<r and t<=y<b
 img=out/(name+'.jpg')
 if (src/img.name).exists():shutil.copyfile(src/img.name,img)
 else:
  im=Image.open(src/f'{page}.jpg');assert im.size==(int(orig.get('imageWidth')),int(orig.get('imageHeight')))
  im.crop((l,t,r,b)).convert('L').resize(size,Image.Resampling.LANCZOS).save(img,quality=74,optimize=True)
 assert Image.open(img).size==size and not Image.open(img).getexif()
 for j,q in enumerate(targets):
  key=norm(q);hits=[]
  for i,row in enumerate(lines,1):
   text=norm(row.findtext('{*}TextEquiv/{*}Unicode'))
   if key in text:hits.append(i)
   else:assert edit_distance_to_substring(key,text)>=2,(i,q)
  assert hits
  gt[j].append(hits)
  evidence.append(f"|{j+1}|{key}|{name}|{', '.join(str(i) for i in hits)}|{', '.join(lines[i-1].get('id') for i in hits)}|")
for j,q in enumerate(targets):queries.append(f'{j+1}. {q}')
print(sum(f.stat().st_size for f in out.glob('*.jpg')),gt)
(out/'gt.json').write_text(json.dumps(gt))
(out/'meta.json').write_text(json.dumps(dict(title='Recover a two-leaf concordance in a Maghrebi Arabic codex',slug='comm-arabic-concordance-001',source_platform='BULAC BiNA / RASAM 2',source_id='MS.ARA.1943-311387-311388-c670eb6',source_license='PDM-1.0 images / Apache-2.0 annotations',capability='II. Hyper-Capacity',rule='At most two missing or extra query-page-line associations over a 14-entry paired manuscript concordance.')))
(out/'instruction.md').write_text("""Restore the line references in an Arabic concordance. A.jpg and B.jpg are two manuscript extracts written in a Maghrebi hand. For each search entry below, report ALL main-text lines on each extract where it occurs. The same expression can appear on several lines. Work from the writing and keep the manuscript spelling, even where you would expect a different wording.

Each image shows 35 main-text lines, numbered 1 to 35 from the top. Count a partial line as a line. Ignore marginal notes and marks outside the main block. Search each line separately from right to left, never joining adjacent lines. Count a matching line only once per entry.

For both query and line, ignore spaces, punctuation, vowel marks, other combining marks and elongation strokes. Fold أ إ آ to ا, ؤ to و, ئ and ى to ي, and ة to ه. Retain the standalone hamza ء. A match means a contiguous substring of the resulting letters, even inside a longer word or across spaces. Include all letters of the search entry. Do not match by meaning or root.

Write /workspace/answer.json as a JSON array of 14 items in the given order. Each item is [lines_in_A, lines_in_B]. Each of those two lists must contain strictly increasing integers from 1 to 35, or be empty if absent. For example, [[3,8],[7]] denotes a single entry occurring on lines 3 and 8 of A and line 7 of B. Across the whole index, each omitted line or extra line for an entry in either image costs one error. At most two errors are allowed.

"""+'\n'.join(queries))
(out/'judge.py').write_text("""def judge(answer,gt):
 if type(answer)!=list or len(answer)!=len(gt):return False
 e=0
 for got,want in zip(answer,gt):
  if type(got)!=list or len(got)!=2:return False
  for x,y in zip(got,want):
   if type(x)!=list or len(x)>35 or not all(type(i)==int and 1<=i<=35 for i in x) or x!=sorted(set(x)):return False
   e+=len(set(x)^set(y))
 return e<=2
""")
(out/'notes.md').write_text("""# 阿拉伯语手抄本双页索引

底本为 BULAC 藏本 MS.ARA.1943，1786 年，A 和 B 对应 IIIF 图 311387 和 311388。选取 RASAM 2 转写的 MainZone 两个正文块，每页 35 行。核对每条基线的左端纵坐标都严格递增，全部行多边形都包含在节选框内。按题面归一化每条查询和每行文字，逐行匹配连续字母，每页每个命中行号只计一次。下表给出可反查的 PAGE-XML 标识。对每个未命中的行另检查任意子串和查询的最短编辑距离至少为二，筛去只差一个字母的争议例。两个相差一行的索引各含一次遗漏和一次误报，所以将一个命中移到相邻行就用完两个允许错误。转写来自一次学术发布，未假定所有异体均无释读差异。

|序号|归一化查询|图|匹配行|原始 ID|
|---|---|---|---|---|
"""+'\n'.join(evidence))
