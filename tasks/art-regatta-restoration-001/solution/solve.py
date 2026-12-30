"""Survey reconstruction. The semantic readings are manual, the mechanical fit is not."""
import csv
import os
import json
from pathlib import Path
from collections import Counter

from inspect_film import NAMES,measure,register,sightings
from search import fits


def observations(path):
    # Public visual checkpoints in inspection.tsv. See INSPECTION.md for how
    # to independently read them using inspect_film.py, including occlusions.
    readings={}
    plates=[]
    anatomy=dict(gills='F',beak='C',bell='B',drum='D',feathers='C',scales='F')
    with Path(__file__).with_name('inspection.tsv').open() as f:
        for row in csv.DictReader(f,delimiter='\t'):
            t,place,mark=int(row['frame']),row['reference'],row['landmark']
            if place in NAMES:
                readings[t,place]=anatomy[mark]
            else:
                # The printer put the bow at left. Convert the three sail
                # subjects from page order into physical stern-to-bow order.
                plates.append(tuple(mark[:2]+mark[2:][::-1]))
    drive=register(measure(path))
    raw=[]
    for name,times in zip(NAMES,sightings(drive)):
        raw.append([readings[round(t),name] for t in times])
    return raw,drive,plates


def physical(raw,signs):
    # Store along static top-rim travel to the right, starting at the crown.
    rings=[]
    for series,s in zip(raw,signs):
        ring=[None]*24
        for j,y in enumerate(series):
            ring[(-int(s)*j)%24]=y
        rings.append(ring)
    return rings


def optimize(rings,plates):
    for band,values in zip(rings,zip(*plates)):
        assert Counter(band)==Counter(values)
    viable=sorted((sum(i for i,d in plan),plan[1:]) for plan in fits(rings,plates))
    assert viable
    assert len(viable)==1 or viable[0][0]<viable[1][0]
    return viable


if __name__=='__main__':
    ws=Path(os.environ.get('VLE_WORKSPACE_DIR','/workspace'))
    raw,drive,plates=observations(ws/'theatre.mp4')
    rings=physical(raw,[1 if line[0,0]>0 else -1 for line in drive])
    viable=optimize(rings,plates)
    (ws/'answer.json').write_text(json.dumps({'settings':viable[0][1]})+'\n')
