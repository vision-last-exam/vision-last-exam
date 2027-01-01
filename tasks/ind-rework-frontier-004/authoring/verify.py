"""Author-only check. Run with Python 3.11, outside the solver container."""
from pathlib import Path
import json
import itertools
import math

root = Path(__file__).resolve().parents[1]
assets = root / "environment/assets"
gt = json.loads((root / "tests/gt.json").read_text())
ref = next(iter(gt["rows"].values()))

def load(name):
    return json.loads((root / "authoring" / name).read_text())

import functools
data=load('events.json')
states=data['history']
faults={}
requires=dict(zip('CDEFGHJKL','AABCCDEHJ'))
for j,(before,after) in enumerate(zip(states,states[1:]),1):
    for k in set(before)-set(after):
        faults.pop(k,None)
    for k in sorted(set(after)-set(before)):
        parent=requires.get(k)
        if parent and parent not in after:
            faults[k]=j
        elif parent in faults:
            faults[k]=faults[parent]
    assert faults==data['events'][j-1][2]
assert gt['state']==states[-1]
assert gt['flag']==''.join(sorted(faults))
assert gt['root']==','.join(str(faults[k]) for k in sorted(faults))
@functools.cache
def cost(left):
    if not set(left)&set(faults):return 0
    return min(gt['cost'][k]+cost(left.replace(k,'')) for k in left
               if any(not set(group)&set(left) for group in gt['access'][k]))
assert cost(states[-1])==gt['best']
print("All incident origins reproduced. Minimum downtime",gt['best'])
