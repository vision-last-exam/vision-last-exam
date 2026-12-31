#!/bin/sh
set -eu
cd "${VLE_WORKSPACE_DIR:-/workspace}"
python3 - <<'PY'
from PIL import Image, ImageFilter
from pathlib import Path
from math import sqrt
import json

def planes(path):
    raw = Image.open(path)
    return [raw.crop((0, j, 128, j+128)).tobytes() for j in range(0, raw.height, 128)]

def smooth(values):
    pixels = bytes(max(0, min(255, round(v))) for v in values)
    blurred = Image.frombytes("L", (128,128), pixels).filter(ImageFilter.GaussianBlur(2))
    return list(blurred.tobytes())

def corr(a, b):
    n = len(a)
    def norm(v):
        return sqrt(n*sum(x*x for x in v)-sum(v)**2)
    return (n*sum(x*y for x,y in zip(a,b))-sum(a)*sum(b))/(norm(a)*norm(b))

def loss(r,n,s,m):
    if r>=60 or s>=80 or n<=34 or m<=31:
        return 128
    return 128+126*((n-r)/(n+r)-(m-s)/(m+s))

opt = smooth(loss(*p) for p in zip(*planes("reflectance.png")))
scores = {}
for i in range(1,161):
    weak, strong = planes(f"radar_{i:03d}.png")
    amplitude = smooth(abs(x-128) for x,y in zip(weak,strong))
    scores[i] = corr(opt,amplitude)
print(sorted(scores.items(), key=lambda item: -item[1])[:5])
Path('answer.json').write_text(json.dumps({'radar': max(scores,key=scores.get)})+'\n')
PY
