"""Cross-check chronological labels by the archive paths and volumes by clipped mesh integrals."""

from pathlib import Path
import numpy as np
import zipfile, sys, json, re
from build import mesh, frame


def area(t):
    # Signed projected area of a triangle times mean depth. Vertical side caps give zero.
    a, b, c = t.transpose(1, 0, 2)
    n = (b[:, 2] - a[:, 2]) * (c[:, 0] - a[:, 0]) - (b[:, 0] - a[:, 0]) * (
        c[:, 2] - a[:, 2]
    )
    return np.sum(n * (a[:, 1] + b[:, 1] + c[:, 1])) / 6


def clip(t, j, x, s):
    # Split crossing triangles into up to two. Maintain winding.
    ok = (t[:, :, j] - x) * s >= 0
    ct = ok.sum(1)
    out = [t[ct == 3]]
    for count in [1, 2]:
        mask = ct == count
        h = t[mask]
        if not len(h):
            continue
        leading = np.argmax(ok[mask] if count == 1 else ~ok[mask], axis=1)
        i = np.arange(len(h))
        a, b, c = [h[i, (leading + u) % 3] for u in range(3)]

        def hit(y):
            return a + (y - a) * ((x - a[:, j]) / (y[:, j] - a[:, j]))[:, None]

        p, q = hit(b), hit(c)
        if count == 1:
            out.append(np.stack([a, p, q], 1))
        else:
            out.extend([np.stack([p, b, c], 1), np.stack([p, c, q], 1)])
    return np.concatenate(out, axis=0)


def check(source, root):
    measurements = json.loads((root / "measure.json").read_text())
    arc = zipfile.ZipFile(next(source.glob("*.zip")))
    ids = sorted(
        (int(fn.split("WS")[-1].split(".")[0]), fn)
        for fn in arc.namelist()
        if fn.endswith(".ply")
    )
    vol = []
    assert len(ids) == len(measurements)
    for pair, info in zip(ids, measurements):
        stage, fn = pair
        assert stage == info["stage"] and info["original"] == fn
        for v, simplex in mesh(arc, fn):
            p = frame(v) @ np.array(info["r"]) + info["x"]
            total = np.zeros(2)
            for block in simplex:
                selected = block[np.max(p[block, 2], axis=1) > -10]
                if not len(selected):
                    continue
                t = clip(p[selected], 2, -10, 1)
                t = clip(t, 2, 1, -1)
                for side, s in enumerate([-1, 1]):
                    total[side] += area(clip(clip(t, 0, 0, s), 0, s * 22, -s))
            vol.append(abs(total))
            print(
                "solid",
                stage,
                np.round(abs(total), 4),
                "delta",
                np.round(abs(total) - info["v32"], 4),
                flush=True,
            )
    vol = np.array(vol)
    reference = np.array([q["v32"] for q in measurements])
    print("maximum", np.max(abs(vol - reference)))
    assert np.max(abs(vol - reference)) < 2
    gt = json.loads(
        (
            root / "gt.json"
            if (root / "gt.json").exists()
            else root.parent / "tests/gt.json"
        ).read_text()
    )
    expected_order = "".join(t["asset"] for t in measurements if 0 < t["stage"] < 5)
    assert expected_order == gt["order"]
    losses = -np.diff(np.vstack((vol[:5], np.median(vol[5:], axis=0))), axis=0)
    print(
        "independent signed volume changes",
        np.round(losses, 4).tolist(),
        "L1",
        float(abs(losses - gt["loss"]).sum()),
    )
    assert abs(losses - gt["loss"]).sum() < 12
    assert np.allclose(
        -np.diff(np.vstack((reference[:5], np.median(reference[5:], axis=0))), axis=0),
        gt["loss"],
        atol=1e-5,
    )


if __name__ == "__main__":
    check(
        Path(sys.argv[1]),
        Path(sys.argv[2]) if len(sys.argv) > 2 else Path(__file__).parent,
    )
