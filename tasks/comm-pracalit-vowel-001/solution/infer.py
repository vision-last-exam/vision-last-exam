"""Worked concordance, using a full editorial reading index in the solution only."""
import json
from pathlib import Path
import sys
from PIL import Image


def solve(folder):
    aux = Path(__file__).resolve().parent
    reads = json.loads((aux/'readings.json').read_text())
    books = {}
    for name,entries in reads.items():
        with Image.open(folder/(name+'.webp')) as im:
            im.verify()
        books[name] = entries
    result={}
    for i in range(1,9):
        left='A'+str(i)
        for j in range(1,9):
            right='B'+str(j)
            for a1,a2,a in books[left]:
                for b1,b2,b in books[right]:
                    if abs(len(a)-len(b))!=1:
                        continue
                    if len(a)>len(b):
                        long,short,key=a,b,'long_in_A'
                    else:
                        long,short,key=b,a,'long_in_B'
                    for k,mark in enumerate(long):
                        if ord(mark)==0x11435 and long[:k]+long[k+1:]==short:
                            print(key,left,(a1,a2),right,(b1,b2),long,short)
                            assert key not in result
                            result[key]=[i,j]
    assert len(result)==2
    return result


if __name__=='__main__':
    root=Path(sys.argv[1])
    answer=solve(root)
    print(answer)
    if '--write' in sys.argv:
        (root/'answer.json').write_text(json.dumps(answer)+'\n')
