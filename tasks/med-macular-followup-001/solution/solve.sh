#!/bin/sh
set -eu
cd "${VLE_WORKSPACE_DIR:-/workspace}"
python3 - <<'PY'
from pathlib import Path
from PIL import Image, ImageFilter, ImageChops
from math import cos, sin, radians, sqrt
import json


def detail(image):
    # Suppress the diffuse background and limit the effect of bright dye pools.
    f = image.filter(ImageFilter.GaussianBlur(1.7))
    g = image.filter(ImageFilter.GaussianBlur(8))
    z = ImageChops.subtract(f, g, scale=1, offset=128)
    return [max(-1, min(20, v-128)) for v in z.tobytes()]


def corr(a,b):
    n = len(a)
    norm = lambda v: sqrt(n*sum(t*t for t in v) - sum(v)**2)
    return (n*sum(x*y for x,y in zip(a,b))-sum(a)*sum(b))/(norm(a)*norm(b))


# Common geometry recovered in derivation.md. No candidate index is fixed.
u = .9375*cos(radians(2))
v = .9375*sin(radians(2))
affine = (u, v, 766-160*(u+v), -v, u, 734-160*(u-v))
a = Image.open('dye_A.png').convert('L')
reference = detail(a.transform((320,320), Image.Transform.AFFINE, affine, Image.Resampling.BILINEAR))
scores = {i: corr(reference, detail(Image.open(f'field_{i:02d}.png').convert('L')))
          for i in range(1,56)}
print(sorted(scores.items(), key=lambda kv: -kv[1])[:3])
Path('answer.json').write_text(json.dumps({'field': max(scores, key=scores.get)})+'\n')
PY
