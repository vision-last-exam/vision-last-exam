"""Rebuild the two registers from Alexander O'Neill's Pracalit ground truth."""
from collections import Counter, defaultdict
from pathlib import Path
import io
import json
import random
import re
import sys
import zipfile
import xml.etree.ElementTree as ET

from PIL import Image


def read(z, start):
    pages = {}
    for f in sorted(z.namelist()):
        if '/page/' not in f or f.startswith('__') or not f.endswith('.xml'):
            continue
        stem = Path(f).stem
        if not stem.startswith(start):
            continue
        number = int(stem[-3:])
        rows = []
        for line in ET.fromstring(z.read(f)).findall('.//{*}TextLine'):
            s = (line.findtext('{*}TextEquiv/{*}Unicode') or '').strip()
            if not re.search('[\U00011400-\U00011434]', s):
                continue
            points = line.find('{*}Coords').get('points')
            xy = [tuple(map(int, w.split(','))) for w in points.split()]
            x, y = zip(*xy)
            rows.append((s, (min(x),min(y),max(x),max(y))))
        pages[number] = stem, rows
    return pages


def segments(pages):
    index = defaultdict(list)
    marks = []
    pending = ''
    start = None
    for n, (_, rows) in sorted(pages.items()):
        for i,(text, _) in enumerate(rows, 1):
            for c in text:
                if 0x11400 <= ord(c) <= 0x11434:
                    if not pending:
                        start = (n,i)
                    pending += c
                    marks.append('')
                elif pending and 0x11435<=ord(c)<=0x11449:
                    marks[-1]+=c
                if ord(c) in (0x964,0x965,0x1144b,0x1144c):
                    if pending:
                        index[pending].append([start,(n,i),marks])
                        marks=[]
                    pending = ''
    return index


def panel(z, files, book, n, dest):
    stem, lines = book[n]
    next_count = 2 if len(lines)==6 else 1
    groups = [(book[n-1][0],book[n-1][1][-1:]),(stem,lines),(book[n+1][0],book[n+1][1][:next_count])]
    strips = []
    for source,rows in groups:
        with Image.open(io.BytesIO(z.read(files[source]))) as image:
            for _, (x,y,r,b) in rows:
                pad = (b-y)//6
                rect = max(0,x-12),max(0,y-pad),min(image.width,r+12),min(image.height,b+pad)
                strips.append(image.crop(rect).convert('L'))
    W = max(p.width for p in strips)+18
    H = sum(p.height for p in strips)+14*(len(strips)+1)+56
    can = Image.new('L',(W,H),255)
    top = 14
    for i,p in enumerate(strips):
        if i==1 or i==len(strips)-next_count:
            can.paste(80,(0,top+13,W,top+15))
            top += 28
        can.paste(p,(9,top))
        top += 14+p.height
    can.save(dest,quality=85,method=6)
    print(dest.name, can.size,dest.stat().st_size)


def build(root,out):
    assets = out/'assets'
    assets.mkdir(parents=True,exist_ok=False)
    with zipfile.ZipFile(root/'export_job_3435367.zip') as z:
        files = {Path(f).stem:f for f in z.namelist() if f.endswith('.jpg') and not f.startswith('__')}
        books = [read(z,s) for s in ('Madhyama','p')]
        assert list(map(len,books)) == [102,97]
        x,y = map(segments,books)
        common = sorted(x.keys() & y.keys())
        assert len(common)==8 and all(len(x[t])==len(y[t])==1 for t in common)
        keys = {}
        for book,lookup,letter in zip(books,(x,y),'AB'):
            ids = sorted(lookup[t][0][0][0] for t in common)
            assert len(set(ids))==8
            random.Random('ms-table-01'+letter).shuffle(ids)
            keys[letter] = ids
            for j,n in enumerate(ids,1):
                assert len(book[n][1])==(10 if letter=='A' else 6)
                panel(z, files, book,n,assets/f'{letter}{j}.webp')
        gold = {}
        diff = []
        items = []
        for t in common:
            xx,yy = x[t][0], y[t][0]
            a,b = keys['A'].index(xx[0][0])+1, keys['B'].index(yy[0][0])+1
            edits=[(idx+1,l,r) for idx,(l,r) in enumerate(zip(xx[2],yy[2])) if l!=r]
            diff.append([a,b,edits])
            if len(edits)==1:
                i,l,r=edits[0]
                if l.replace(chr(0x11435),'')==r and len(l)==len(r)+1:
                    assert 'long_in_A' not in gold
                    gold['long_in_A']=[a,b]
                if r.replace(chr(0x11435),'')==l and len(r)==len(l)+1:
                    assert 'long_in_B' not in gold
                    gold['long_in_B']=[a,b]
            items.append([a,b,xx[:2],yy[:2],len(t)])
        assert len(gold)==2
        (out/'marks.json').write_text(json.dumps(sorted(diff),indent=1)+'\n')
        print('segments',sum(map(len,x.values())),sum(map(len,y.values())), 'links',gold)
        print('bytes',sum(f.stat().st_size for f in assets.iterdir()))
        (out/'lookup.json').write_text(json.dumps(dict(pages=keys,matches=sorted(items)),indent=1)+'\n')
        (out/'gt.json').write_text(json.dumps(gold)+'\n')


if __name__ == '__main__':
    build(Path(sys.argv[1]),Path(sys.argv[2]))
