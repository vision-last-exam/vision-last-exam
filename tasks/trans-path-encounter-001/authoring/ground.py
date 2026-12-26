"""Select and audit path-crossing vs simultaneous proximity examples, using UCI 536. No extrapolation."""

import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent


def read():
    f = ROOT / "motion.csv"
    assert hashlib.sha256(f.read_bytes()).hexdigest() in {
        "6d58b908d0e9a766ed56ead31642e51b04ffc57bb0d5404518df1e6fed06d2fb",
        "0f76304fa2890335723e2c9c08e2ff15bffc1b80f5cc6752c35bdcd7e1de543a",
    }
    scenes = defaultdict(list)
    with f.open() as h:
        for r in csv.DictReader(h):
            key = int(r["oid"])
            ids, xs, ys = [
                json.loads(r[k]) for k in ["other_oid", "other_x", "other_y"]
            ]
            assert len(set(ids)) == len(ids) == len(xs) == len(ys)
            others = {
                int(i): [x, y]
                for i, x, y in zip(ids, xs, ys)
                if i != key and np.isfinite([x, y]).all()
            }
            scenes[key].append(
                (
                    round(float(r["timestamp"]) * 10),
                    [float(r["x"]), float(r["y"])],
                    others,
                )
            )
    for v in scenes.values():
        v.sort()
    return scenes


def measure(a, b):
    d = np.linalg.norm(a[:, None] - b[None, :], axis=2)
    i, j = map(int, np.unravel_index(np.argmin(d), d.shape))
    t = int(d.diagonal().argmin())
    return (float(d[i, j]), float(d[t, t]), i, j, t)


def intervals(scenes, n=51):
    for key, v in scenes.items():
        for start in range(0, len(v) - n + 1, 3):
            s = v[start : start + n]
            if not all(u[0] + 1 == w[0] for u, w in zip(s, s[1:])):
                continue
            p = np.array([u[1] for u in s])
            if np.linalg.norm(p[0] - p[-1]) < 2:
                continue
            ids = set.intersection(*(set(u[2]) for u in s))
            rest = {}
            for j in sorted(ids):
                b = np.array([u[2][j] for u in s])
                if (
                    np.linalg.norm(b[0] - b[-1]) < 2
                    or np.linalg.norm(b[1:] - b[:-1], axis=1).max() > 3
                ):
                    continue
                d, m, i, k, t = measure(p, b)
                if d > 18 or m < 0.2:
                    continue
                rest[j] = b, (d, m, i, k, t)
            if len(rest) >= 2:
                yield key, s[0][0], p, rest
