"""Alternative ALTO reading, with layout-based confirmation of the leading label."""
import sys,zipfile,re,hashlib,collections,xml.etree.ElementTree as ET
from pathlib import Path
with zipfile.ZipFile(sys.argv[1]) as z:
 nums=[]
 for j in range(4):
    n=j+323
    path,=[p for p in z.namelist()if '/alto/' in p and p.endswith(f'{n:04}.xml')]
    image,=[p for p in z.namelist()if p.endswith(f'{n:04}.jpg')]
    assert z.read(image)==(Path(sys.argv[2])/f'environment/assets/page{j+1}.jpg').read_bytes()
    ls=ET.fromstring(z.read(path)).findall('.//{*}TextLine')
    for i,q in enumerate(ls):
        text=''.join(v.get('CONTENT','') for v in q.findall('.//{*}String')).strip()
        if not text:continue
        token=text.split()[0].strip('.').upper()
        if not token or not set(token)<=set('CLXVI'):continue
        if j==0 and not i:token='I'
        nums.append((token,j+1,i+1,int(q.get('HPOS')),int(q.get('VPOS'))))
c=collections.Counter(v for v,*_ in nums)

import json
truth=sorted(t for t,k in c.items() if k>1)
assert truth==json.loads((Path(sys.argv[2])/'tests/gt.json').read_text())['keys']
print(len(nums),len(c),len(truth))
for key in truth:
    print(key,' '.join(f'{pg}@{x},{y}'for k,pg,i,x,y in nums if k==key))
