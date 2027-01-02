"""Check Group 03 against the separate published annotations, outside the blind task."""
import csv
import hashlib
import io
import json
from pathlib import Path
from zipfile import ZipFile

def read(name, entry, digest):
    with ZipFile(Path(name + '.zip')) as z:
        b = z.read(name + '/' + entry)
    assert hashlib.sha256(b).hexdigest() == digest
    return b

stem = "TB_DPIP_Group_03-master_new"
s = read('speech', 'speech_3.csv', 'b6561e87e134139b5c1b7d30d00984ca6a810e2955e11fd7990727388ec2be95')
a = read('action', stem + '_actions_coordinate_based.csv', '30f3f16d4c8c187ed4c8c3c42033d06a26cf14d6daaf6855a2b1463f94f53b26')
j = read('structure', stem + '.json', '27e276cb5d37732f4658de2918fb7997b8b9d52023067c5f81ae10876a7fe53e')
for row in csv.reader(io.StringIO(s.decode('utf-8', errors='replace'))):
    if row and row[0] in {'41.08', '96.46', '122.88', '143.9', '153.14'}:
        print(row[0], row[2])
for row in csv.reader(io.StringIO(a.decode('utf-8'))):
    if row and row[1] in {'74.533','76.044','80.225','108.897','113.846','116.897','118.774','120.076'}:
        print(row[1], row[4])
pos = {}
for _, t, key, verb, xy in json.loads(j)['events']:
    if float(t) > 151:
        break
    if verb in ('move', 'place'):
        pos[key] = xy
    elif verb == 'delete':
        pos.pop(key, None)
for key in ('gs2','rs2','ys1','gs3','ys2','rl1','os2','os3','ys3','rs7'):
    print(key, pos[key])
