"""Profile each candidate against an entire discrete geometry grid.

Pass a directory of public images, the JSON output printed by solve.py and
an output path. Refit all other line assignments, then relax the initial
angle constraint separately for each file. No source map is used.
"""
import importlib.util
import json
from pathlib import Path
import sys
import time

solution = Path(__file__).resolve().parents[1] / "solution/solve.py"
if not solution.exists():
    solution = Path(__file__).resolve().parents[1] / "independent/rings/portable.py"
spec = importlib.util.spec_from_file_location("solver", solution)
s = importlib.util.module_from_spec(spec)
spec.loader.exec_module(s)
np = s.np
target = int(np.flatnonzero(s.GRID == s.CENTER + 105)[0])
columns = s.L[s.L != target]
other = [s.L[s.L != i] for i in s.L]


def forced(mat, i):
    p = np.empty(len(s.L), dtype=int)
    p[i] = target
    p[other[i]] = columns[s.linear_sum_assignment(
        mat[np.ix_(other[i], columns)], maximize=True)[1]]
    return float(mat[s.L, p].mean(dtype=float)), p


def angular(edge, q):
    return float(sum(m[i, j] for m, i, j in zip(edge, q[:-1], q[1:])))


def grids(y, turns, angles, sd=7):
    sampled = turns[s.R[:, None], (angles[:, None]-s.ANG) % s.N].reshape(-1, y.shape[-1])
    loc = np.ascontiguousarray(y.transpose(1, 0, 2))
    centres = s.CENTER + np.arange(-25, 26, 2.5)
    mid = int(round((y.shape[1]-1)/20))*10
    maximum = (y.shape[1]-1)/(2*s.CENTER)
    scales = np.arange(np.ceil(0.83/s.PITCH*20), np.floor(maximum*20)+1)/20
    for radial in range(-20, 21, 5):
        x = ((s.RADII+radial)[:, None]*np.cos(s.PHI)).ravel()
        yy = ((s.RADII+radial)[:, None]*np.sin(s.PHI)).ravel()
        dy = yy[:, None, None]+centres[None, :, None]-s.GRID
        w = np.exp(-0.5*(dy/sd)**2).astype("f")
        w *= np.repeat(s.RADII, s.N)[:, None, None]
        w /= s.normalisation(w)
        flat = w.reshape(len(x), -1)
        for column in range(mid-40, mid+41, 10):
            for scale in scales:
                ix = np.rint(column+scale*x).astype(int).clip(0, len(loc)-1)
                vote = np.einsum("kmd,kd->mk", loc[ix], sampled)
                matrices = (vote@flat).reshape(len(s.L), len(centres), len(s.L))
                for y0, mat in zip(centres, matrices.transpose(1, 0, 2)):
                    yield (float(scale), column, float(y0), radial), mat


def record(value, p, q, geo):
    return dict(score=float(value), y_cm=s.GRID[p].tolist(),
                start_deg=(q*360/s.N).tolist(), geometry=list(geo))


def experiment(directory, fit, output):
    tic = time.perf_counter()
    straight, rings = s.load(directory)
    g = fit["geometry"]
    y, z = s.features(straight, rings, g["timing_offset"], 50, 350, 5, False)
    turns = np.stack([a[np.rint(s.ANG*p/s.N).astype(int)]
                      for a, p in zip(z, g["periods"])])
    edge = s.neighbours(turns, .4)
    q = np.rint(np.array(g["starting_deg"])*s.N/360).astype(int)
    geo = (g["traces_per_cm"], g["centre_column"], g["centre_y_cm"], g["radial_bias_cm"])
    mat = s.similarities(y, turns, geo, 7)[s.R, q].sum(0)
    offset = angular(edge, q)
    base = [record(val+offset, p, q, geo)
            for val, p in (forced(mat, i) for i in s.L)]
    assert abs(max(r["score"] for r in base)-fit["score"]) < 1e-5
    keep = [[] for _ in s.L]
    count = 0
    for h, matrix in grids(y, turns, q):
        count += 1
        bound, _ = s.assign(matrix)
        for i in s.L:
            if len(keep[i]) >= 3 and bound+1.e-6 < keep[i][-1][0]:
                continue
            v, p = forced(matrix, i)
            if len(keep[i]) < 3 or v > keep[i][-1][0]:
                keep[i] = sorted(keep[i]+[(v, p, h)], key=lambda r: -r[0])[:3]
    assert count == fit["steps"][-1]["transforms"]
    print("calibrations", count, "seconds", time.perf_counter()-tic, flush=True)
    rows = []
    for i, candidates in enumerate(keep):
        runs = []
        for val, p, h in candidates:
            votes = s.similarities(y, turns, h, 7)
            path = [record(val+offset, p, q, h)]
            for _ in range(12):
                _, a = s.path(votes[:, :, s.L, p].mean(2), edge)
                value, new = forced(votes[s.R, a].sum(0), i)
                path.append(record(value+angular(edge, a), new, a, h))
                if np.array_equal(p, new):
                    break
                p = new
            runs.append(path)
        best = max([base[i]]+[r for path in runs for r in path], key=lambda r:r["score"])
        rows.append(dict(line=int(i+1), fixed=base[i], grid=runs[0][0],
                         relaxed=best, attempts=runs))
        print(i+1, *(round(rows[-1][a]["score"], 8) for a in ("fixed", "grid", "relaxed")), flush=True)
    for row in rows:
        for key in ("fixed", "grid", "relaxed"):
            row[key]["gap"] = max(a[key]["score"] for a in rows)-row[key]["score"]
    result = dict(seconds=time.perf_counter()-tic, geometries=count, results=rows)
    output.write_text(json.dumps(result, indent=2)+"\n", encoding="utf8")


if __name__ == "__main__":
    experiment(Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_bytes()), Path(sys.argv[3]))
