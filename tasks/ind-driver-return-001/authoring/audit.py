"""Reproduce measurement audits on the released clips."""
from pathlib import Path
import json
import os
import sys
import wave
import numpy as np

root = Path(__file__).resolve().parents[1]
ws = root/"environment"/"assets"
os.environ["VLE_WORKSPACE_DIR"] = str(ws)
sys.path.insert(0,str(root/"solution"))
import solve

truth = json.loads((root/"tests"/"gt.json").read_text())["holes"]
w = ws/"tighten.wav"
def unpack(rows):
    return [solve.slots(np.array(row[1:]).reshape(5,2))[0] for row in rows]

label = dict(zip(unpack(solve.manual),"ABCDEFGH"))
route = np.array([label[j] for j in unpack(solve.powered)])
edges = np.array([0,74,115,152,180,241,281,330,378])
def select(runs):
    centers = [5*(a+b) for a,b in runs]
    return np.histogram(centers,bins=edges)[0] >= 2
mask = select(solve.whirs(w))
def baseline(name,guess):
    guess = list(guess)
    print(name, ''.join(guess), len(set(guess)&set(truth)), "shared",guess==truth)

baseline("no media / metadata",[])
baseline("assume one buzz per visit",[])
baseline("audio and same order", np.array(list("ABCDEFGH"))[mask])
baseline("audio and reversed order", np.array(list("HGFEDCBA"))[mask])
baseline("four longest contact windows",route[np.sort(np.argsort(np.diff(edges))[-4:])])
baseline("keep four earliest", route[:4])
baseline("four consecutive clockwise from first powered", [label[i] for i in [4,5,6,7]])
for d in [2,4,6]:
    baseline("rotate by "+str(45*d), [label[(s+d)%8] for s,hit in zip(unpack(solve.powered),mask) if hit])
tests=passes=0
for level in (.35,.45,.55,.65,.75,.85):
    for width in (7,8,9):
        for gap in (1,2,3):
            tests += 1
            visits=select(solve.whirs(w,level,width,gap))
            passes += int(list(route[visits])==truth)
            if not np.array_equal(mask,visits):
                print("miss", level,width,gap, route[visits])
print("detector exact",passes,tests)
with wave.open(str(w)) as f:
    x = np.frombuffer(f.readframes(f.getnframes()),dtype="<i2").astype(float)
for t in [13.95,14.44,17.05,17.51]:
    i=round(t*16000)
    y=x[i-960:i+960]
    spec=abs(np.fft.rfft(y*np.hanning(len(y))))
    print(t,"rms",round(np.std(y),2),"treble/bass dB",round(10*np.log10((spec[240:]**2).sum()/(spec[1:120]**2).sum()),2))
