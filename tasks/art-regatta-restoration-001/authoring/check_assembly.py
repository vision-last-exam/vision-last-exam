"""Independent kinematic audit of a sealed shop record, before imaging."""
import json
from math import cos, sin, pi
from collections import Counter
from pathlib import Path
import sys

def survey(book):
    axes=book['carriers']
    assert len(axes)==5
    assert all(sum(row['stations'])==12 and len(row['stations'])==24 for row in axes)
    assert all(abs(sum(row['strokes']))==24 and
               sorted(map(abs,row['strokes']))==[3,3,4,4,5,5] for row in axes)
    assembled=[]
    for t in range(24):
        design=0
        for rail,(n,d) in zip(axes,[[0,1]]+book['shifts']):
            # Rotate every local support in 3-space and find the one nearest the crown.
            theta=(n+t*d)*pi/12
            distance=[]
            for index in range(24):
                x=475*sin(index*pi/12)
                y=475*cos(index*pi/12)
                xx=x*cos(theta)+y*sin(theta)
                yy=y*cos(theta)-x*sin(theta)
                distance.append((xx**2+(yy-475)**2)**.5)
            assert min(distance)<1e-9 and sorted(distance)[1]>120
            design=2*design+rail['stations'][distance.index(min(distance))]
        assembled.append(design)
    assert assembled==book['performance']
    assert Counter(assembled)==Counter(book['suite'])
    print('All 24 crown displays agree with the workshop and the portfolio.')
    return {'settings':book['shifts']}

if __name__=='__main__':
    gt=survey(json.loads(Path(sys.argv[1]).read_text()))
    if len(sys.argv)>2:
        with open(sys.argv[2],'x') as fd:print(json.dumps(gt),file=fd)
