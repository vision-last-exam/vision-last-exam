"""Independent reverse collation from the task boxes, matched to full manuscript lines."""
from pathlib import Path as P
import sys, re,json,unicodedata as U,xml.etree.ElementTree as ET
from PIL import Image
import hashlib
def parse(s):
    return ''.join(c for c in U.normalize('NFD',s.lower()) if c in 'αβγδεζηθικλμνξοπρςστυφχψω').replace('ς','σ')
def verify(source,task):
    lookup={}
    for j in (10,11,12,13):
        orig=Image.open(source/f'6791 ({j}).png').convert('L')
        assert orig.tobytes()==Image.open(task/f'environment/assets/{j}.png').convert('L').tobytes()
        xml=ET.parse(source/f'6791 ({j}).xml')
        for line in xml.findall('.//{*}TextLine'):
            layout=line.findtext('./{*}TextEquiv/{*}Unicode') or ''
            linewords=[parse(q)for q in layout.split()]
            for token in line.findall('{*}Word'):
                data=token.find('{*}Coords').attrib['points']
                ns=list(map(int,re.findall(r'\d+',data)))
                x=ns[::2];y=ns[1::2]
                loc=(j,min(x),min(y),max(x),max(y))
                value=parse(token.findtext('./{*}TextEquiv/{*}Unicode')or '')
                lookup.setdefault(loc,[]).append([value,linewords])
    records={}
    for row in (task/'instruction.md').read_text().splitlines():
        if re.fullmatch(r'\d+( \d+){5}',row):
            i,*key=map(int,row.split())
            (v,words),=lookup[tuple(key)]
            assert len(v)>=5 and v in words and i not in records
            records[i]=v
    assert sorted(records)==list(range(1,265))
    # Stable least-significant-digit passes, starting at the far end of the reversed key.
    abc='αβγδεζηθικλμνξοπρστυφχψω'
    ids=sorted(records)
    for offset in range(max(map(len,records.values())),0,-1):
        bins=[[]for _ in range(25)]
        for i in ids:
            v=records[i]
            b=0 if len(v)<offset else abc.index(v[-offset])+1
            bins[b].append(i)
        ids=[t for bucket in bins for t in bucket]
    assert ids==json.loads((task/'tests/gt.json').read_text())['order']
    return records
if __name__=='__main__':
    print(json.dumps(verify(P(sys.argv[1]),P(sys.argv[2])),ensure_ascii=False))
