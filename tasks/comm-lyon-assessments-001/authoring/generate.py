"""Build a historical tax register collation task from DReMAR."""
from pathlib import Path as P
from PIL import Image
import json,sys,re,xml.etree.ElementTree as ET
from data import entries
o=P(sys.argv[1]);o.mkdir(exist_ok=True,parents=True)
s=P(sys.argv[2])if len(sys.argv)>2 else P(__file__).resolve().parent/'sample'
cache=P(sys.argv[3])if len(sys.argv)>3 else None
if cache:cache.mkdir(exist_ok=True)
plates=[('A',19,20,(675,300,2600,1470),5),('B',19,20,(2950,250,5010,2130),8),('C',22,21,(3020,255,4950,2060),5),('D',16,15,(2900,355,4990,3110),12)]
L={};notes=[];g={};queries=[];index=0
for p,imnum,xmlnum,box,n in plates:
 f=s/f'{xmlnum}.xml';doc=ET.parse(f)
 lines=doc.findall('.//{*}TextLine')
 def line(i):return ''.join(t.get('CONTENT','') for t in lines[i].iter()if t.tag.endswith('String'))
 def lineid(i):return lines[i].get('ID')
 def base(v):return re.sub(r'[^a-z]','',v.lower())
 image=s/f'{imnum}.jpg'
 if image.exists():
  im=Image.open(image).crop(box).convert('L');im.info.clear();im=im.resize(tuple(round(0.81*u)for u in im.size),Image.Resampling.LANCZOS);im.save(o/f'{p}.jpg',quality=86,optimize=True)
 else:(o/f'{p}.jpg').write_bytes((s/f'{p}.jpg').read_bytes())
 if cache:(cache/f.name).write_bytes(f.read_bytes());(cache/f'{p}.jpg').write_bytes((o/f'{p}.jpg').read_bytes())
 g[p]=[];queries.append(f'\n{p}.jpg')
 for j,(z,ids,phrase,k,b,a,clue)in enumerate(entries[index:index+n],1):
  assert z==xmlnum
  assert base(phrase)in base(''.join(line(i)for i in ids)),(phrase,[line(i)for i in ids])
  assert ('⟦'in line(k))==bool(b)
  for i in ids+[k]:
   h=lines[i];x=int(h.get('HPOS'));y=int(h.get('VPOS'));w=int(h.get('WIDTH'));r=int(h.get('HEIGHT'))
   assert x>=box[0] and y>=box[1] and x+w<=box[2] and y+r<=box[3],(p,i,x,y,x+w,y+r)
  g[p].append([phrase,b,a]);queries.append(f'{j}. {clue}')
  notes.append(f'|{p}{j}|{phrase}|{b}|{a}|{line(k)}|'+', '.join(lineid(i)for i in ids+[k])+'|')
 index+=n
assert index==len(entries)==30
print('bytes',sum(p.stat().st_size for p in o.glob('*.jpg')))
(o/'gt.json').write_text(json.dumps(g,ensure_ascii=False))
(o/'meta.json').write_text(json.dumps(dict(title='Reconcile names and assessments in the Lyon property register of 1388',slug='comm-lyon-assessments-001',source_platform='Archives municipales de Lyon and DReMAR, Zenodo',source_id='10.5281/zenodo.13757090, AML CC1, mss2',source_license='CC-BY-4.0',capability='III. Super-Decoding',rule='All 30 text fields must match word for word after the stated case, punctuation and space normalization. All 60 integer amounts must match exactly.')))
(o/'instruction.md').write_text("""Restore the property index for a Middle French assessment register from Lyon, 1388. The four scans show excerpts from the manuscript. For each lookup below, recover the specified words and reconcile them with the principal assessment in francs written to the RIGHT of the description. Distinguish that assessment from the annual rents, debts, areas and other quantities in the body text, from marginal duplicates on the left, and from totals below the accounts.

A record is [text, canceled, standing]. The last two fields are nonnegative integers. If the right-hand assessment was crossed out, report that amount as canceled, otherwise use 0. For standing give the surviving amount, including a replacement when present. If the whole item and assessment are canceled without replacement, use 0 for standing. Corrections in the body alone do not cancel the assessment. A brace can apply one amount to more than one line.

Read the Roman numerals using ordinary values, including ix for nine and xl for forty, and allow repeated unit strokes as in iiii for four. A raised xx multiplies the preceding count by twenty and a raised c by one hundred. Add any following ordinary numeral. Ignore the abbreviation for francs. Use each written assessment as it stands even if a page total seems inconsistent.

Use the manuscript spellings for names and places. Join split words across lines. Do not translate or modernize. Use only unaccented Latin letters, spaces, apostrophes and hyphens. Ignore letter case, apostrophes and hyphens. Separate words with spaces. Leading, trailing and repeated spaces are ignored, but word boundaries matter. Every letter must match the archival transcription, including the distinctions between u and v and between i, j and y. No spelling errors are allowed. Text requested after a word excludes that word unless the clue says to include it. Quoted locator spellings in the clues are approximate.
"""+'\n'.join(queries)+"""

Write /workspace/answer.json as an object with exactly the keys "A", "B", "C", "D". The respective values are lists of 5, 8, 5 and 12 records in the stated order. Each record must contain exactly the three fields [text, canceled, standing]. All 30 records must match exactly in all three fields after the stated text normalization. One incorrect record fails the task.
""")
(o/'judge.py').write_text("""import re


def words(text):
    return text.lower().replace("'", "").replace("-", "").split()


def judge(answer, gt):
    if type(answer) is not dict or answer.keys() != gt.keys():
        return False
    for page, expected in gt.items():
        records = answer[page]
        if type(records) is not list or len(records) != len(expected):
            return False
        for row, target in zip(records, expected):
            if type(row) is not list or len(row) != 3:
                return False
            text, canceled, standing = row
            if type(text) is not str or not re.fullmatch("[A-Za-z '-]+", text):
                return False
            if words(text) != words(target[0]):
                return False
            if any(type(v) is not int or v < 0 for v in (canceled, standing)):
                return False
            if row[1:] != target[1:]:
                return False
    return True
""")
(o/'notes.md').write_text("""# Lyon assessments

DReMAR, Julie Bordier and colleagues, DOI 10.5281/zenodo.13757090. Archives municipales de Lyon, AML CC1, Livre du Vaillant de Lyon, 1388. CC BY 4.0. The four images are grayscale study crops of manuscript scans. ALTO transcription was prepared in eScriptorium using a pre-existing scholarly transcription and manual correction.

Associate each description with the amount in its own right column. A3 has both the description and the amount struck through. B1 and B2 each show lx struck out before four twenties. In B7 the change is in the text and the assessment survives. In D6 nine hundreds are followed by twelve. On C the first valuation is shared by the first two descriptions. Follow individual written amounts, not any later arithmetic total. Copy only the requested words and remove line breaks inside words. The source IDs are given in the order of the textual lines followed by the assessment line.

|Item|Words|Canceled|Standing|Written assessment|ALTO IDs|
|---|---|---|---|---|---|
"""+'\n'.join(notes))
