from pathlib import Path as P
import io,zipfile,xml.etree.ElementTree as E
from PIL import Image
import sys
z=zipfile.ZipFile(sys.argv[1])
samples=[]
for n in range(323,327):
 q,=[p for p in z.namelist() if '/alto/' in p and p.endswith(f'{n:04}.xml')]
 im,=[p for p in z.namelist() if p.endswith(f'{n:04}.jpg')]
 img=Image.open(io.BytesIO(z.read(im)))
 for j,s in enumerate(E.fromstring(z.read(q)).findall('.//{*}TextLine')):
    line=''.join(v.get('CONTENT','')for v in s.findall('.//{*}String')).strip()
    if not line:continue
    k=line.split()[0].strip('.')
    if ((n==323 and j<5) or k.lower()=='l' or k.upper() in ['XLVIIII','LI','XLIX','XLVIII']):
        x,y=int(s.get('HPOS')),int(s.get('VPOS'))
        print(n,j,x,y,line[:58],file=sys.stderr)
        samples.append(img.crop((x-60,y-45,x+830,y+140)))
out=Image.new('RGB',(890,185*len(samples)))
for j,s in enumerate(samples):out.paste(s,(0,j*185))
out.save(sys.stdout.buffer,'JPEG',quality=90)
