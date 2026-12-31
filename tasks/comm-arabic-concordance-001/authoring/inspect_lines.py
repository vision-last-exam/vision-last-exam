"""Extract full-width strips of the disputed lines from the submitted JPEG, using PAGE vertical bounds."""
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
import numpy as np
from PIL import Image, ImageDraw
from index import clean

root = Path(__file__).resolve().parents[1]
source, out = map(Path, sys.argv[1:])
out.mkdir(exist_ok=True)
def read(path):
    return json.loads((root/path).read_text())

queries = [x.split('. ', 1)[1] for x in (root/'instruction.md').read_text().splitlines() if x[:1].isdigit()]
raw = np.asarray(Image.open(root/'environment/assets/folio.jpg'))
tiles = raw.reshape(32,160,16,96).transpose(0,2,1,3).reshape(512,160,96).copy()
for i,(_,_,rotation) in enumerate(read('authoring/positions.json')):
    if rotation:
        tiles[i] = tiles[i,::-1,::-1]
pages = np.asarray(read('authoring/layout.json'))
sites = set()
for v in ['v6','v6.1']:
    path = Path('authoring/trials')/v/'metrics.json'
    if (root/path).exists():
        m=read(path)
        sites.update((s,i,q)for q,s,i in m['omissions'] + m['additions'])
rows=[]
images=[]
for face,(tag,file_id,top,height) in enumerate([('F',311387,158,2550),('B',311388,357,4064)]):
    ids=pages[:,:,face]
    if face:
        ids=ids[:,::-1]
    image=tiles[ids-1].transpose(0,2,1,3).reshape(2560,1536)
    xml=ET.parse(source/f'{file_id}.xml')
    main,=[z for z in xml.findall('.//{*}TextRegion') if 'MainZone' in z.get('custom','')]
    lines=main.findall('{*}TextLine')
    assert len(lines)==35
    for s,i,q in sorted(sites):
        if s!=tag:
            continue
        line=lines[i-1]
        text=line.findtext('{*}TextEquiv/{*}Unicode')
        found=clean(queries[q-1]) in clean(text)
        assert found==(i in read('tests/gt.json')['index'][q-1][face])
        points=line.find('{*}Coords').get('points').split()
        ys=[int(u.split(',')[1])for u in points]
        y0=round((min(ys)-top)*2560/height)-6
        y1=round((max(ys)-top)*2560/height)+6
        assert 0<=y0<y1<=2560
        label=f'Q{q} {s}{i}'
        rows.append(dict(site=label,query=queries[q-1],source_line=text,normalized=clean(text),
                         present=found,pixel_range=[y0,y1]))
        part=Image.fromarray(image[y0:y1])
        strip=Image.new('L',(1672,part.height+6),255)
        strip.paste(part,(132,3))
        ImageDraw.Draw(strip).text((6,part.height//2-10),label,fill=0,font_size=21)
        images.append(strip)
sheet=Image.new('L',(1672,sum(s.height for s in images)),255)
y=0
for strip in images:
    sheet.paste(strip,(0,y))
    y+=strip.height
sheet.save(out/'lines.jpg',quality=92)
(out/'lines.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
print('Disputed query/face/line combinations',len(rows))
