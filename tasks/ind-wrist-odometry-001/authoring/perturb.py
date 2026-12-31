"""Apply the fixed appearance or subpixel sampling changes before cropping. Run from the task root."""

import json
import sys
from pathlib import Path

import cv2 as cv
import numpy as np

BASE = Path.cwd()
sys.path[:0] = [str(BASE / "solution"), str(BASE / "tests")]
import evaluate
import reconstruct

assets = BASE / "environment/assets"
source = json.loads((assets / "recorder.json").read_text())
gt = json.loads((BASE / "tests/gt.json").read_text())
original = reconstruct.crops


def shift(k):
    table = np.clip(np.arange(256, dtype=int) + k, 0, 255).astype("uint8")
    return lambda f: cv.LUT(f, table)


def study(name, func):
    reconstruct.crops = lambda frame: original(func(frame))
    answer = reconstruct.solve(str(assets / "input.mp4"), source)
    m = evaluate.metrics(answer["path"], gt)
    score = dict(
        condition=name,
        reward=m["reward"],
        paired=m["paired"],
        out_of=m["total"],
        worst_fraction=min(a["paired"] / a["blocks"] for a in m["takes"]),
        local_pass=sum(z["local_ok"] for z in m["takes"]),
        counters_pass=sum(u["drift_ok"] for z in m["takes"] for u in z["arms"]),
    )
    print(json.dumps(score), flush=True)


if __name__ == "__main__":
    if "--subpixel" in sys.argv:
        for x, y in [(0.5, 0.5), (-0.5, -0.5), (0.5, -0.5), (-0.5, 0.5)]:
            matrix = np.array([[1, 0, x], [0, 1, y]], dtype=np.float32)
            study(
                f"resample dx={x} dy={y} pixels",
                lambda f: cv.warpAffine(
                    f,
                    matrix,
                    (320, 180),
                    flags=cv.INTER_LINEAR,
                    borderMode=cv.BORDER_REPLICATE,
                ),
            )
        sys.exit(0)
    study("unaltered", lambda f: f)
    study("brightness +6", shift(6))
    study("brightness -6", shift(-6))
    study("Gaussian blur, sigma 0.8 px", lambda f: cv.GaussianBlur(f, (5, 5), 0.8))
    study(
        "JPEG quality 85",
        lambda f: cv.imdecode(
            cv.imencode(".jpg", f, [cv.IMWRITE_JPEG_QUALITY, 85])[1], cv.IMREAD_COLOR
        ),
    )
