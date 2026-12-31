"""Controlled diagnostic, not a blind solve. Run from the task root with Python, NumPy and Pillow."""
import json
from pathlib import Path
import numpy as np
from PIL import Image

def read(name):
    return json.loads(Path(name).read_text())

def profiles(a):
    x = a.astype(float)
    x -= x.mean(axis=1, keepdims=True)
    return x / np.maximum(1e-10, np.linalg.norm(x, axis=1, keepdims=True))

def scores(tiles, vertical):
    if vertical:
        tiles = tiles.transpose(0, 2, 1)
    trailing = profiles(tiles[:, 3:-3, -3:].mean(2))
    leading = profiles(tiles[:, 3:-3, :3].mean(2))
    scores = trailing @ leading.T
    np.fill_diagonal(scores, -np.inf)
    return scores

def rank(mat, source, truth):
    # Rank 1 must be a strict winner, ties are counted against the true match.
    return (mat[source] >= mat[source, truth][:, None]).sum(1)

im = np.asarray(Image.open('environment/assets/folio.jpg'))
raw = im.reshape(32, 160, 16, 96).transpose(0, 2, 1, 3).reshape(512, 160, 96).copy()
for i, (_, _, flip) in enumerate(read('authoring/positions.json')):
    if flip:
        raw[i] = raw[i, ::-1, ::-1]
ids = np.asarray(read('authoring/layout.json')).reshape(256, 2)
front = raw[ids[:, 0] - 1]
back = raw[ids[:, 1] - 1, :, ::-1]
results = {}
for vertical, step, label in [(False, 1, 'right'), (True, 16, 'down')]:
    src = np.array([i for i in range(256) if (i // 16 if vertical else i % 16) < 15])
    dst = src + step
    fm = scores(front, vertical)
    bm = scores(back, vertical)
    f, b, both = [rank(m, src, dst) for m in (fm, bm, fm + bm)]
    rescued = (both == 1) & (f > 1) & (b > 1)
    entries = []
    for j in np.flatnonzero(rescued):
        x, y = src[j], dst[j]
        entries.append(dict(from_pair=ids[x].tolist(), to_pair=ids[y].tolist(),
                            front_rank=int(f[j]), back_rank=int(b[j]), combined_rank=1))
    results[label] = dict(total=len(src), front_only=int(sum(f == 1)), back_only=int(sum(b == 1)),
                          combined=int(sum(both == 1)), neither_alone=int(sum(rescued)),
                          examples=entries[:3])
print(json.dumps(results, indent=2))
