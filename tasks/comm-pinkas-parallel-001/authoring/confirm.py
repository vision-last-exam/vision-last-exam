"""Validate a second way, this time ordering word polygons geometrically.
This does not import build.py or reuse its line text for the word check.
"""
from pathlib import Path
from itertools import groupby,combinations
from collections import defaultdict
import xml.etree.ElementTree as ET
import json
import re
import sys
import zipfile


def scores(data):
    # Inspect all long candidate pairs at once, retaining their best run.
    suffixes=defaultdict(list)
    for k,s in data.items():
        for i in range(len(s)-18):
            suffixes[s[i:i+19]].append((k,s[i:]))
    best={}
    for bucket in suffixes.values():
        for (ka,a),(kb,b) in combinations(bucket,2):
            if ka[0]==kb[0]:
                continue
            n=next((i for i,(x,y) in enumerate(zip(a,b)) if x!=y),min(len(a),len(b)))
            pair=tuple(sorted((ka,kb)))
            best[pair]=max(n,best.get(pair,0))
    return sorted(((v,k) for k,v in best.items()),reverse=True)


def read(e):
    return re.sub("[^א-ת]","",e.findtext("{*}TextEquiv/{*}Unicode") or "")


def center(e):
    points=e.find("{*}Coords").get("points").split()
    return sum(int(p.split(",")[0]) for p in points)/len(points)


def main(folder,task):
    z=zipfile.ZipFile(folder/"pinkas_dataset.zip")
    book=json.loads((task/"authoring/source_rows.json").read_text())
    registered=json.loads((task/"tests/gt.json").read_text())["lines"]
    by_line={}
    by_word={}
    count=0
    for name in (n for n in z.namelist() if n.endswith(".xml")):
        count+=1
        page=ET.fromstring(z.read(name))
        lines=page.findall(".//{*}TextLine")
        if Path(name).name in book["empty"]:
            assert not lines
            continue
        num,=[int(k) for k,v in book.items() if v==Path(name).name]
        for j,line in enumerate(lines,1):
            if not read(line):
                continue
            by_line[num,j]=read(line)
            words=sorted(line.findall("{*}Word"),key=center,reverse=True)
            by_word[num,j]="".join(map(read,words))
    assert count==30
    print("scans, usable line records, line-word agreement",count,len(by_line),sum(by_line[k]==by_word[k] for k in by_line))
    for label,src in (("line",by_line),("word",by_word)):
        result=scores(src)
        print(label,result[:3])
        assert [list(k) for k in result[0][1]]==registered
        assert result[0][0]>result[1][0]
    for row in registered:
        a=tuple(row)
        assert by_line[a]==by_word[a]
        print(a,by_word[a])
    folded={k:s.translate(str.maketrans("ךםןףץ","כמנפצ")) for k,s in by_word.items()}
    result=scores(folded)
    print("final-letter variants folded",result[:2])
    assert [list(k) for k in result[0][1]]==registered


if __name__=="__main__":
    main(Path(sys.argv[1]),Path(__file__).resolve().parents[1])
