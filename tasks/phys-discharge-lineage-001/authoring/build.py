"""Extract measurements from one reported lightning flash, without published figure annotations."""

import sys, io, zipfile, random, json
from pathlib import Path
from PIL import Image
import numpy as np
from scipy.io import loadmat
from scipy.signal import find_peaks


def pulses(d):
    x = loadmat(d / "Data_for_Fig_03.mat")["data2"].ravel()
    s = abs(np.diff(x.reshape(-1, 10).mean(1)))
    m = find_peaks(s, distance=2700, height=0.65)[0]
    p = [int(i + 1) * 10 for i in m if i > 300000]
    assert len(p) == 8
    return p, x


def frames(d, j):
    with zipfile.ZipFile(d / f"Data_for_Fig_{j:02d}.zip") as f:
        names = sorted(k for k in f.namelist() if k.endswith(".jpg"))
        x = np.stack(
            [np.array(Image.open(io.BytesIO(f.read(k))).convert("L")) for k in names]
        )
    jump = int(np.argmax(np.diff(x.mean((1, 2))))) + 1
    ids = [int(Path(k).stem) for k in names]
    assert all(np.diff(ids) == 1)
    return x[: jump + 1], ids[: jump + 1]


def run(d, out):
    field, x = pulses(d)
    seq = list(range(9, 15))
    # Return strokes 1-4, 7, 8 are the ones with detailed image records in Fig. 9-14.
    order = dict(zip(seq, (1, 2, 3, 4, 7, 8)))
    waves = sorted(order.values())
    random.Random(204391).shuffle(seq)
    random.Random(631945).shuffle(waves)
    assets = out / "assets"
    assets.mkdir(exist_ok=False, parents=True)
    back = {}
    answer = []
    proof = {"videos": {}, "field": {}}
    times = []
    for e, rs in enumerate(waves):
        p = field[rs - 1]
        letter = chr(ord("A") + e)
        back[rs] = letter
        y = x[p - 8000 : p + 4800]
        assert len(y) == 12800
        np.savetxt(assets / (letter + ".csv"), y, fmt="%.9g")
        proof["field"][letter] = [rs, p]
    for i, num in enumerate(seq, 1):
        stack, ids = frames(d, num)
        err = []
        for n, img in enumerate(stack):
            path = assets / f"V{i}_{n:02}.webp"
            Image.fromarray(img).save(path, quality=93, method=4)
            a = np.asarray(Image.open(path).convert("L")).astype(float) - img
            err.append(float(np.mean(a * a)))
        rs = order[num]
        answer.append(back[rs])
        delta = field[rs - 1] - 250 * ids[-1]
        proof["videos"][f"V{i}"] = [num, ids[0], ids[-1], rs, delta]
        times.append(delta)
        print(
            i,
            proof["videos"][f"V{i}"],
            "rms",
            round(np.mean(err) ** 0.5, 4),
            flush=True,
        )
    assert np.ptp(times) < 250
    gt = {"links": "".join(answer), "catch": back[8], "restart": back[4]}
    (out / "gt.json").write_text(json.dumps(gt, indent=1) + "\n")
    (out / "source.json").write_text(json.dumps(proof, indent=1) + "\n")
    print(gt, sum(f.stat().st_size for f in assets.iterdir()))


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
