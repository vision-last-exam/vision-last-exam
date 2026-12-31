"""Worked collation of the decisive handwritten lines, not an OCR engine.
Run authoring/confirm.py for the exhaustive independent source checks.
"""
import csv
from difflib import SequenceMatcher
from itertools import combinations
import json
from pathlib import Path
import sys

from PIL import Image


def read(root,export=False):
    table=list(csv.reader((root/"lines.csv").open()))[1:]
    boxes={(int(p),int(i)):tuple(map(int,box)) for p,i,*box in table}
    # Visual readings and a competing occurrence without the office title.
    register={(16,29):'יששכר בן לא"א מה"ר משה ר\' מענדלש ז"ל בכרך גבאי קהל יצ"ו',
              (20,27):'יששכר בן לא"א מה"ר משה ר\' מענדלש ז"ל בכרך גבאי קהל י"ץ',
              (20,44):'יששכר בן לא"א מה"ר משה ר\' מענדלש ז"ל בכרך'}
    for key in register:
        page,line=key
        with Image.open(root/f"page_{page:02}.webp") as im:
            crop=im.crop(boxes[key])
            if export:
                crop.resize((crop.width*2,crop.height*2)).save(f"read_{page}_{line}.png")
    return {k:"".join(x for x in s if "א"<=x<="ת") for k,s in register.items()}


if __name__=="__main__":
    root=Path(sys.argv[1])
    readings=read(root,"--show" in sys.argv)
    matches=[]
    for a,b in combinations(readings,2):
        if a[0]==b[0]:
            continue
        length=SequenceMatcher(None,readings[a],readings[b],autojunk=False).find_longest_match().size
        matches.append((length,a,b))
    n,u,v=max(matches)
    result=json.dumps({"lines":[u,v]})
    print(n,result)
    if "--write" in sys.argv:
        (root/"answer.json").write_text(result+"\n")
