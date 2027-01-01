"""Sensitivity and modality checks. No archive labels needed."""

from pathlib import Path
import sys, itertools
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solution"))
from infer import setup, estimate, candidates, hypotheses, assignment, arrive, lla, root
from collections import Counter

from infer import with_sites, blocks, rank

public = setup()
wave_init = {k: estimate(k, public) for k in public["delay_seconds"]}
records = rank(public, wave_init, *candidates(), blocks())
print("best and next station assignments", records[:2], flush=True)
survey = with_sites(public, records[0][1])
print("conditional on inferred station linkage", flush=True)
waves = {k: estimate(k, survey) for k in survey["delay_seconds"]}
pts, idx = candidates()
print("Airwave directions", waves)
for band in ((0.5, 4), (1.0, 8.0), (2.0, 12.0)):
    loc = survey["array"]
    st = np.stack([lla(v, loc[0])[:2] for v in loc])
    a = []
    for k in waves:
        raw = np.loadtxt(root / (k + ".csv"), delimiter=",").T
        vals, vs = arrive(raw, st, band)
        a.append(int(vals.argmax()))
    print("Band", band, a)
for ae0, s0 in ((7, 0.1), (1e6, 0.1), (7, 1e6)):
    q = hypotheses(survey, waves, pts, idx, azerr=ae0, spread=s0)
    answer, x, code = assignment(q)
    print(ae0, s0, answer, x)
    if code is not None:
        print("rival", assignment(q, code)[:2])
r = Counter()
for ae, t, e, c in itertools.product(
    [5, 8, 12], [0.08, 0.12], [3, 5, 8], [0.30, 0.31, 0.32]
):
    q = hypotheses(survey, waves, pts, idx, azerr=ae, spread=t, locerr=e, celerity=c)
    ans, loss, key = assignment(q)
    r[ans] += 1
print(r, flush=True)
rng = np.random.default_rng(5143)
for sd in [1, 2, 4, 8]:
    r = Counter()
    for i in range(80):
        p = pts + rng.normal(0, sd, pts.shape)
        w = {k: (v[0] + rng.normal(0, 2), v[1], v[2]) for k, v in waves.items()}
        q = hypotheses(survey, w, p, idx)
        r[assignment(q)[0]] += 1
    print(sd, r.most_common(4), flush=True)
