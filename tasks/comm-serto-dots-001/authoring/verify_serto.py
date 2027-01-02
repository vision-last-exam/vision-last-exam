"""Independently extract and compare the marks. Usage: python verify_serto.py page.zip [model_stream]"""
from collections import Counter
from pathlib import Path
import re,sys,zipfile,xml.etree.ElementTree as ET

def distance(a,b):
    row=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        new=[i]
        for j,y in enumerate(b,1):
            new.append(min(row[j]+1,new[-1]+1,row[j-1]+int(x!=y)))
        row=new
    return row[-1]

def extract(path):
    out=''
    with zipfile.ZipFile(path) as z:
        for n,filename in enumerate(['0003_00000018.xml','0004_00000019.xml']):
            entry,=[p for p in z.namelist() if Path(p).name==filename]
            rows=[]
            for q in ET.fromstring(z.read(entry)).iterfind('.//{*}TextLine'):
                s=q.findtext('{*}TextEquiv/{*}Unicode') or ''
                if len(s)<=20: continue
                pts=q.find('{*}Coords').attrib['points'].split()
                y=sum(int(x.split(',')[1]) for x in pts)/len(pts)
                if 250<y<1970:rows.append((y,s))
            assert len(rows)==(17,18)[n]
            page=''
            for i,(y,s) in enumerate(sorted(rows),1):
                symbols=''.join('USD'[[775,776,803].index(ord(c))] for c in re.findall('[\u0307\u0308\u0323]',s))
                words=' '.join(w for w in s.split() if re.search('[\u0307\u0308\u0323]',w))
                print(i,round(y),symbols or '-',words)
                page+=symbols
            print(filename,page,len(page),Counter(page))
            out+=page
    return out

if __name__=='__main__':
    result=extract(sys.argv[1])
    print(result,len(result),Counter(result))
    if len(sys.argv)>2:
        prediction=sys.argv[2]
        print(len(prediction),Counter(prediction),distance(result,prediction))
