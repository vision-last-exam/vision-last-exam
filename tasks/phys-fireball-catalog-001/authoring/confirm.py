"""Independent identity checks against the UTC tables and observations.
Read the site sequence from acquisition files. Rebuild each trace by direct seeking.
No use of the optimizer or its point selections.
"""

import json, sys, io, zipfile, re
from pathlib import Path
from datetime import datetime, timezone
from PIL import Image
import numpy as np
from build import readxlsx

here = Path(__file__).resolve().parent
base = here.parent
assets = base / "environment" / "assets"
source = Path(sys.argv[1])
files = json.loads((here / "members.json").read_text())
public = json.loads((assets / "survey.json").read_text())
with zipfile.ZipFile(source / "tables.zip") as z:

    def rows(part):
        f = next(k for k in z.namelist() if part in k and k.endswith("xlsx"))
        return next(iter(readxlsx(io.BytesIO(z.read(f)))))[1][3:]

    pressure = [r for r in rows("infrasound") if r["A"].startswith("2006")]
    sky = [r for r in rows("astrometry") if r["A"].startswith("2006")]
counts = {}
for r in pressure:
    counts[r["A"]] = counts.get(r["A"], 0) + 1
chosen = {r["A"]: r for r in pressure if counts[r["A"]] == 1}
assert len(chosen) == 6
expect = {(r["A"], n) for r in sky if r["A"] in chosen for n in r["AF"]}


def epoch(e):
    return (
        datetime.strptime(e, "%Y%m%d_%H%M%S").replace(tzinfo=timezone.utc).timestamp()
    )


catalog = {}
for lab, a in files["signals"].items():
    stream = np.loadtxt(assets / (lab + ".csv"), delimiter=",", dtype=np.int64)
    assert stream.shape == (2000, 4)
    recs = [s.split() for s in (source / a["segments"]).read_text().splitlines()]
    tests = []
    for name, item in chosen.items():
        tick = round(100 * epoch(name) + 100 * float(item["AS"])) - 1000
        if not any(0 <= tick - round(float(r[2]) * 100) < int(r[7]) for r in recs):
            continue
        x = np.full((2000, 4), np.nan)
        for r in recs:
            delta = tick - round(float(r[2]) * 100)
            b, e = max(0, -delta), min(int(r[7]) - delta, 2000)
            if b >= e:
                continue
            j = int(r[0][-1]) - 1
            with (source / r[16]).open("rb") as f:
                f.seek(int(r[17]) + 4 * (delta + b))
                x[b:e, j] = np.frombuffer(f.read((e - b) * 4), ">i4")
        if np.all(np.diff(x, axis=0) == np.diff(stream, axis=0)):
            tests.append(name)
    assert tests == [a["utc"]]
    utc = tests[0]
    assert (
        float(chosen[utc]["AS"]) - 5
        <= public["delay_seconds"][lab]
        <= float(chosen[utc]["AS"]) + 5
    )
    catalog[utc] = lab
    print(
        lab, utc, round(float(chosen[utc]["AT"]), 2), round(float(chosen[utc]["BA"]), 3)
    )
assert set(catalog) == set(chosen)
ans = []
sites = []
geo = {}
for obs in source.glob("2006*-obs.dat"):
    for line in obs.read_text().splitlines():
        item = line.split()
        if len(item) == 5 and item[0] in set("12345") and float(item[1]) < 0:
            geo.setdefault(item[0], set()).add(
                (float(item[2]), float(item[1]), float(item[3]))
            )
assert set(geo) == set(public["station"])
assert all(geo[s] == {tuple(v)} for s, v in public["station"].items())
found = set()
for key, p in sorted(files["images"].items()):
    match = re.match(r"ev_(\d{8}_\d{6}).*_(\d\d)", p["png"])
    assert match
    t = epoch(match[1])
    nearby = [e for e in chosen if abs(epoch(e) - t) <= 3]
    assert len(nearby) == 1
    event = nearby[0]
    n = str(int(match[2]))
    assert n in geo and event == p["utc"]
    sites.append(n)
    found.add((event, n))
    raw = np.array(Image.open(source / p["png"]))
    test = np.array(Image.open(assets / (key + ".png")))
    assert (
        not test[:27, :263].any()
        and np.array_equal(raw[27:], test[27:])
        and np.array_equal(raw[:27, 263:], test[:27, 263:])
    )
    sight = np.loadtxt(assets / (key + ".csv"), delimiter=",")
    assert (
        sight.shape == (336, 3)
        and abs(np.linalg.norm(sight, axis=1) - 1).max() < 0.000002
    )
    ans.append(catalog[event])
assert found == expect and len(found) == len(ans) == 17
assert "".join(sites) == json.loads((base / "tests/gt.json").read_text())["sites"]
print("Verified site sequence", "".join(sites))
assert "".join(ans) == json.loads((base / "tests/gt.json").read_text())["association"]
print(
    "All 17 observatory associations verified. Six records agree on each of four channels.",
    "".join(ans),
)

from scipy.ndimage import map_coordinates

d = source
p = here
for k, f in json.loads((p / "members.json").read_text())["images"].items():
    if (d / f["detection"]).read_text().strip().startswith("["):
        print(k, "old", flush=True)
        continue
    x, y, z, w = np.loadtxt(d / f["detection"], usecols=(4, 5, 6, 7), ndmin=2).T
    grid = np.loadtxt(assets / (k + ".csv"), delimiter=",").reshape(16, 21, 3)
    hats = np.column_stack(
        [
            map_coordinates(g, [y / 32, x / 32], order=1, mode="nearest")
            for g in grid.transpose(2, 0, 1)
        ]
    )
    az = np.deg2rad(90 - w)
    el = np.deg2rad(90 - z)
    true = np.column_stack(
        [np.sin(az) * np.cos(el), np.cos(az) * np.cos(el), np.sin(el)]
    )
    residual = np.rad2deg(
        np.arccos(np.clip(np.sum(hats * true, 1) / np.linalg.norm(hats, axis=1), -1, 1))
    )
    print(
        k,
        len(x),
        round(float(residual.mean()), 4),
        round(float(residual.max()), 4),
        np.round([x.min(), x.max(), y.min(), y.max()]).astype(int).tolist(),
    )
