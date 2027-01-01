"""Run complete solver under perturbations. Ground truth only enters score()."""

from pathlib import Path
import sys
import json
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "solution"), str(ROOT / "tests")]
from invert import predict, read_image, layer, nuclei
from evaluate import check


def score(pred):
    gt = json.loads((ROOT / "tests/gt.json").read_text())
    errors = []
    for k, items in gt.items():
        answer = {i: [x, y] for i, x, y in pred[k]}
        errors.extend(
            [
                np.linalg.norm(np.array([x, y]) - answer[i]) if i in answer else np.inf
                for i, x, y in items
            ]
        )
    return (
        check(json.dumps(pred).encode(), gt),
        int((np.array(errors) <= 4.5).sum()),
        round(float(max(errors)), 4),
    )


def main():
    image = read_image(ROOT / "environment/assets")
    print("Detected core positions", nuclei(layer(image)).tolist())
    log = {}
    ref = predict(image, log)
    print("Reward, hits, largest residual in px", score(ref))
    for k in ["bootstrap_A", "bootstrap_B", "axis", "seed_errors"]:
        print(k, log[k])
    for k in "ABDE":
        r = log[k]
        print(
            k,
            (
                r
                if k in "AB"
                else {a: v for a, v in r.items() if a not in ("candidates", "top_rows")}
            ),
        )

    def one(name, gain=1, **kw):
        try:
            val = score(predict(image * gain, **kw))
        except (RuntimeError, ValueError, IndexError, np.linalg.LinAlgError) as e:
            val = (0, str(e))
        print(name, gain, kw, val, flush=True)

    for gain in [0.98, 0.99, 1.01, 1.02]:
        one("image gain", gain)
    for scatter in [0.32, 0.34, 0.36, 0.38, 0.40, 0.42]:
        one("photometric prior", scatter=scatter)
    for w in [0.25, 0.5, 1.5, 2.0]:
        one("sector prior", weight=w)
    for tex in [0, 4, 8, 10, 12, 14]:
        one("neighborhood term", texture=tex)
    for s in [(1.6, 1.0), (1.75, 1.1), (2.25, 1.3), (2.5, 1.4)]:
        one("arc scale", smooth=s)
    for blend in [0.2, 0.35, 0.65, 0.80]:
        one("centering", blend=blend)
    for axis in [13, 14, 18, 20]:
        one("axis smoothing", axis_scale=axis)


if __name__ == "__main__":
    main()
