"""Alternative transcription lookup using DOM, independent Unicode handling and direct spans."""
from xml.dom.minidom import parse
from pathlib import Path
import re,sys,json
root=Path(__file__).resolve().parents[1]
def fold(s):
 s=re.sub('[أإآ]','ا',s).replace('ؤ','و').replace('ئ','ي').replace('ى','ي').replace('ة','ه')
 return re.sub('[^ء-غف-ي]','',s)
qs=[fold(l)for l in (root/'instruction.md').read_text().split('Search entries')[-1].strip().splitlines()]
hits=[[[],[]]for q in qs]
for face,pg in enumerate([311387,311388]):
 page=parse(str(Path(sys.argv[1])/f'{pg}.xml'))
 zone,=[z for z in page.getElementsByTagName('TextRegion')if 'MainZone' in z.getAttribute('custom')]
 lines=zone.getElementsByTagName('TextLine')
 assert len(lines)==35
 for i,line in enumerate(lines,1):
  text=fold(line.getElementsByTagName('Unicode')[0].firstChild.data)
  for j,q in enumerate(qs):
   if any(text[a:a+len(q)]==q for a in range(len(text))):hits[j][face].append(i)
print(json.dumps(hits))
