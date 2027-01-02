"""Run with the original LFR MATLAB file, in the same directory as check_swaps.py."""

from pathlib import Path
import sys, csv, json
import numpy as np
from scipy.io import loadmat
from check_swaps import pathcost

u = Path(__file__).parent
T = loadmat(sys.argv[1], squeeze_me=True)["trackData"][:341]
obs = [{int(x[3]): x[:2] - 1 for x in f if np.isfinite(x[3])} for f in T]
s = np.full((len(T), 1 + max(max(t) for t in obs), 2), np.nan)
for i, d in enumerate(obs):
    for k, p in d.items():
        s[i, k] = p
with (u.parent / "environment/assets/gates.csv").open() as fh:
    g = next(r for r in csv.reader(fh) if r[0] == "E")
meas = np.array(g[1:], int).reshape(-1, 3)
lo, hi = meas[3:5, 0]
key = json.loads((u / "gates.json").read_text())["E"][0]
ii = np.arange(151, 195)
# The interior frames are unlabeled to the optimizer, as in check_swaps.py.
for sigma in (None, 1.0, 0.5):
    c = pathcost(s, lo, hi, [key, key], scale=sigma)
    a = max(c[j][key] for j in ii)
    b = min(c[j][48] for j in ii)
    print(
        "scale",
        sigma,
        "max cost increase via true centre",
        a,
        "min increase via other centre",
        b,
    )
    assert a < 1e-6 and b > 1
records = json.loads((u / "paths_E.json").read_text())
rows = []
for k, r in records.items():
    p = np.asarray(r["centres"])
    e = np.linalg.norm(p - s[ii, key], axis=1)
    h = np.linalg.norm(p - s[ii, 48], axis=1)
    rows.append([r["event"][1], float(np.median(e)), int((e > h).sum())])
for name in ["CE", "DI"]:
    z = np.array([q[1:] for q in rows if q[0] == name])
    print(
        name,
        len(z),
        "range of median E error",
        z[:, 0].min(),
        z[:, 0].max(),
        "frames closer to 48",
        z[:, 1].astype(int),
    )
