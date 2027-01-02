"""From two registered field videos and archived profiler transects."""

from pathlib import Path
import numpy as np, cv2, json, sys
from PIL import Image


def station_centres(path, ad):
    # The mapping table is column-major. The MP4 has dropped the last row.
    with path.open() as f:
        next(f)
        p = np.array([list(map(float, next(f).split(",")[:4])) for _ in range(1160)])
    assert np.allclose(p[1159, :2] - p[0, :2], [0.03, 0])
    assert np.allclose(p[1, :2] - p[0, :2], [0, -0.03])
    dx, dy = p[1159, 2:] - p[0, 2:], p[1, 2:] - p[0, 2:]
    return (np.stack([ad["x"], ad["y"]], 1) - p[0, 2:]) @ np.linalg.inv(
        np.stack([dx, dy])
    )


def build(root, dest, seed=508119):
    assets = dest / "environment/assets"
    assets.mkdir(exist_ok=True, parents=True)
    (dest / "tests").mkdir(exist_ok=True)
    order = np.random.default_rng(seed).integers(0, 2, 17)
    v = []
    for i, name in enumerate(("B1", "B2")):
        ad = np.genfromtxt(
            root / f"results/ADCP_data/ADCP_{name}.csv", names=True, delimiter=","
        )
        assert len(ad) == 17 and np.all(np.diff(ad["s"]) > 0)
        v.append(ad["Vsurf"].tolist())
        xy = station_centres(root / f"videos/{name}_ortho_coord.csv", ad)
        capture = cv2.VideoCapture(str(root / f"videos/{name}.mp4"))
        assert capture.get(cv2.CAP_PROP_FPS) == 30
        blocks = []
        for j in range(288):
            ok, im = capture.read()
            assert ok
            crop = np.stack(
                [
                    im[y - 28 : y + 28, x - 28 : x + 28]
                    for x, y in np.rint(xy).astype(int)
                ]
            )
            blocks.append(
                cv2.cvtColor(crop.reshape(-1, 56, 3), cv2.COLOR_BGR2GRAY).reshape(
                    17, 56, 56
                )
            )
        capture.release()
        for j, stack in enumerate(np.stack(blocks, axis=1)):
            values = (
                stack.reshape(16, 18, 56, 56).transpose(0, 2, 1, 3).reshape(896, 1008)
            )
            letter = "ab"[i ^ order[j]]
            Image.fromarray(values).save(
                assets / f"s{j + 1:02}{letter}.png", compress_level=0
            )
    assert np.mean(v[0]) > np.mean(v[1])
    gt = dict(fast_files=["ab"[k] for k in order], fast=v[0], slow=v[1])
    (dest / "tests/gt.json").write_text(json.dumps(gt, indent=2) + "\n")


if __name__ == "__main__":
    build(Path(sys.argv[1]), Path(sys.argv[2]))
