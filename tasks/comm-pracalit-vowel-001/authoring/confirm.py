"""A second collation from PAGE text. No lookup or generator imports."""
import io
import json
from pathlib import Path
import re
import sys
import unicodedata
from xml.etree import ElementTree as ET
import zipfile


def base(s):
    return ''.join(c for c in s if unicodedata.name(c, '').startswith('NEWA LETTER '))


def inventory(z, tag):
    all_segments = {}
    names = [n for n in z.namelist() if '/page/' in n and n.endswith('.xml') and not n.startswith('__') and Path(n).stem.startswith(tag)]
    separators = re.compile('[।॥\U0001144B\U0001144C]+')
    text, addresses = '', []
    for n in sorted(names):
        page = int(Path(n).stem[-3:])
        rows = ET.fromstring(z.read(n)).findall('.//{*}TextLine/{*}TextEquiv/{*}Unicode')
        rank = 0
        for row in rows:
            line = row.text or ''
            if not base(line):
                continue
            rank += 1
            text += line
            addresses.extend([(page,rank)]*len(line))
    i = 0
    for mark in separators.finditer(text):
        x = text[i:mark.start()]
        b = base(x)
        if b:
            start = addresses[i+x.index(b[0])]
            end = addresses[i+x.rindex(b[-1])]
            all_segments.setdefault(b,[]).append((start,end,x))
        i = mark.end()
    return all_segments


def extract(root,pages,path):
    """Collate all eligible readings for the worked oracle, independent of links."""
    out={}
    with zipfile.ZipFile(root/'export_job_3435367.zip') as z:
        for group,tag in [('A','Madhyama'),('B','p')]:
            book = inventory(z,tag)
            for j,n in enumerate(pages[group],1):
                matches = []
                for b,rows in book.items():
                    for start,end,line_text in rows:
                        if start[0]==n:
                            assert end[0]==n or (end[0]==n+1 and end[1]<=(1 if group=="A" else 2))
                            marks=''.join(c for c in line_text if 0x11400<=ord(c)<=0x11449)
                            matches.append([start[1],end[1] if end[0]==n else end[1]+(10 if group=="A" else 6),marks])
                out[group+str(j)] = sorted(matches)
    path.write_text(json.dumps(out,ensure_ascii=False,indent=1)+'\n')
    print('readings',sum(map(len,out.values())))


def audit(root):
    with zipfile.ZipFile(root/'export_job_3435367.zip') as z:
        a = inventory(z,'Madhyama')
        b = inventory(z,'p')
    matches = [(x,y,t) for t in a for x in a[t] for y in b.get(t,[])]
    assert len(matches)==8
    print('inventory',sum(map(len,a.values())),sum(map(len,b.values())))
    # Independent of the numeric interval in build.py. Compare manuscripts before looking up file IDs.
    pages = json.loads(Path(__file__).with_name('lookup.json').read_text())['pages']
    outcome={}
    links = [0]*8
    for x,y,t in sorted(matches):
        ai = pages['A'].index(x[0][0])+1
        bi = pages['B'].index(y[0][0])+1
        print('A',ai,x[:2],'B',bi,y[:2],len(t))
        links[ai-1]=bi
        def text(s):
            return ''.join(c for c in s if 0x11400<=ord(c)<=0x11449)
        t1,t2 = text(x[2]),text(y[2])
        for label,long,short in [('long_in_A',t1,t2),('long_in_B',t2,t1)]:
            if any(unicodedata.name(c,'')=='NEWA VOWEL SIGN AA' and long[:i]+long[i+1:]==short
                   for i,c in enumerate(long)):
                assert label not in outcome
                outcome[label]=[ai,bi]
    gold = json.loads((Path(__file__).resolve().parents[1]/'tests/gt.json').read_text())
    assert sorted(links)==list(range(1,9))
    print(outcome)
    assert gold==outcome
    print(links)
    return a,b


if __name__=='__main__':
    audit(Path(sys.argv[1]))
