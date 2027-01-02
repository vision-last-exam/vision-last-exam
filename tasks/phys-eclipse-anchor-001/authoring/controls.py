"""Use the delivered photos alone. Optionally supply the text output of recompute.py."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path("solution").resolve()))
from solve import cv, np, json, prepare_images, attempt

folder = Path("environment/assets")
info = json.loads((folder / "survey.json").read_text())
site = np.array(json.loads(Path("tests/gt.json").read_text())["station"])
pictures = [cv.imread(str(folder / f["filename"])) for f in info["images"]]
P, m = prepare_images(info, pictures)


def summary(info, P, m, **kw):
    fits = attempt(info, P, m, **kw)
    if not fits:
        return (-1, -1, -1)
    return (
        round(float(np.linalg.norm(fits[0][2] - site)), 1),
        round(float(fits[0][0]), 2),
        fits[0][1],
    )


def sweep():
    if len(sys.argv) > 1:
        for line in Path(sys.argv[1]).read_text().splitlines():
            if line.startswith("alternative "):
                tag, j, *v = line.split()
                alt = dict(info, anchor=np.round(np.array(v, float), 10).tolist())
                print("star", j, summary(alt, P, m), flush=True)
    for n in [30, 40, 55, 70, 85, 100]:
        for cut in [40, 60, 80, 100]:
            p, y = prepare_images(info, pictures, n, cut)
            print("detections", n, cut, summary(info, p, y), flush=True)
    for ff in [31700, 31800, 31900, 32000, 32100, 32200, 32300]:
        print("focal", ff, summary(info, P, m, ff=ff), flush=True)
    for kk in range(6):
        print("optics", kk, summary(info, P, m, kk=kk), flush=True)
    for sigma in (0.5, 1.0, 2.0):
        rng = np.random.default_rng(370)
        scores = [
            summary(info, P, m + rng.normal(size=(2, 2)) * sigma)[0] for j in range(50)
        ]
        print(
            "noise",
            sigma,
            sum(0 <= s <= 250 for s in scores),
            np.percentile(scores, [10, 50, 90]).round(1),
            flush=True,
        )


if __name__ == "__main__":
    sweep()
