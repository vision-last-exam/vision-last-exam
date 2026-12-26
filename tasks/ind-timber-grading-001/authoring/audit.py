"""Validate release files and grade localization baselines using the real verifier."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import cv2 as cv
import numpy as np
from PIL import Image
from scipy.optimize import linear_sum_assignment

ROOT = Path(__file__).resolve().parents[1]
GT = json.loads((ROOT / "tests/gt.json").read_text())
FIELDS = json.loads((ROOT / "authoring/fields.json").read_text())
cv.setNumThreads(1)


def score(folder, answer):
    path = folder / "answer.json"
    if answer is not None:
        path.write_text(json.dumps(answer))
    env = dict(os.environ, VLE_PYTHON=sys.executable, VLE_PRED_FILE=str(path),
               VLE_LOG_DIR=str(folder), VLE_WORKSPACE_DIR=str(folder))
    subprocess.run(["bash", "tests/test.sh"], cwd=ROOT, env=env, check=True,
                   stdout=subprocess.DEVNULL)
    stats = json.loads((folder / "report.json").read_text())
    assert stats["reward"] == int((folder / "reward.txt").read_text())
    return stats


def guesses(gray, template, rng, count):
    # Estimate the board support from the image alone. Fill internal dark pockets
    # so they remain eligible, but keep conveyor edges out of the search.
    keep = (gray > 62).astype(np.uint8)
    contours, _ = cv.findContours((keep == 1).astype(np.uint8), cv.RETR_EXTERNAL,
                                 cv.CHAIN_APPROX_SIMPLE)
    support = np.zeros_like(gray)
    cv.drawContours(support, [max(contours, key=cv.contourArea)], -1, 1, -1)
    support = cv.erode(support, np.ones((65, 65), np.uint8))
    g = gray.astype(np.float32)
    smooth = cv.GaussianBlur(g, (7, 7), 1.6)
    residual = np.fft.fft2(g)
    logmag = np.log(np.abs(residual) + 1e-7)
    spec = np.exp(logmag - cv.blur(logmag, (5, 5)) + 1j * np.angle(residual))
    saliency = np.abs(np.fft.ifft2(spec))**2
    kernel = cv.getStructuringElement(cv.MORPH_ELLIPSE, (41, 41))
    scores = {
        "median_template": np.abs(g - template),
        "canny_density": cv.Canny(smooth.astype(np.uint8), 12, 35).astype(np.float32),
        "laplacian": np.abs(cv.Laplacian(smooth, cv.CV_32F)),
        "spectral_residual": saliency,
        "white_top_hat": cv.morphologyEx(g, cv.MORPH_TOPHAT, kernel),
        "black_top_hat": cv.morphologyEx(g, cv.MORPH_BLACKHAT, kernel),
        "local_variance": cv.blur(g*g, (37, 37)) - cv.blur(g, (37, 37))**2,
        "darkest": -g,
    }
    result = {}
    for label, score_map in scores.items():
        heat = cv.GaussianBlur(score_map, (41, 41), 7)
        keep = support.copy()
        points = []
        for _ in range(count):
            xy = cv.minMaxLoc(heat, mask=keep)[3]
            points.append(list(xy))
            cv.circle(keep, xy, 110, 0, -1)
        result[label] = points
    result["uniform"] = rng.integers(0, GT["size"], (count, 2)).tolist()
    return result


def best_labels(points, kinds, indexed):
    """Give the detector the correct counts and best possible assignment of grades."""
    hits = np.zeros((len(points), len(kinds)), dtype=int)
    for i, (x, y) in enumerate(points):
        r = GT["radius_px"]
        x0, y0 = max(0, x-r), max(0, y-r)
        patch = indexed[y0:y+r+1, x0:x+r+1]
        yy, xx = np.indices(patch.shape)
        for k in np.unique(patch[(xx+x0-x)**2 + (yy+y0-y)**2 <= r*r]):
            if k:
                hits[i, k-1] = 1
    a, b = linear_sum_assignment(hits, maximize=True)
    return [dict(defect_type=kinds[j], point=points[i]) for i, j in zip(a, b)]


def audit(folder):
    frames = GT["frames"]
    assert len(FIELDS) == len(frames) == 24 and set(FIELDS) == set(frames)
    assert len({row["source"] for row in FIELDS.values()}) == 24
    nop = score(folder, None)
    assert nop["reward"] == 0
    subprocess.run(["bash", "solution/solve.sh"], check=True, cwd=ROOT,
                   env=dict(os.environ, VLE_WORKSPACE_DIR=str(folder)))
    oracle = json.loads((folder / "answer.json").read_text())
    result = score(folder, oracle)
    assert result["reward"] == 1
    images, rows = {}, {}
    size = 0
    boards = ROOT / "environment/assets/boards"
    assert {p.name for p in boards.iterdir()} == {k+".jpg" for k in frames}
    for name, kinds in frames.items():
        jpeg = boards / f"{name}.jpg"
        size += jpeg.stat().st_size
        with Image.open(jpeg) as photo:
            assert photo.size == tuple(GT["size"]) and photo.mode == "RGB"
            assert not photo.getexif() and len(photo.applist) == 1
            assert photo.applist[0][0] == "APP0" and photo.applist[0][1].startswith(b"JFIF\0")
        images[name] = cv.imread(str(jpeg), cv.IMREAD_GRAYSCALE)
        mask_path = ROOT / f"tests/masks/{name}.png"
        with Image.open(mask_path) as mask:
            assert mask.size == tuple(GT["size"]) and mask.mode == "L" and not mask.info
            ids = np.asarray(mask)
        assert set(np.unique(ids)) == set(range(len(kinds)+1))
        features = {}
        for item in oracle[name]:
            x, y = item["point"]
            key = int(ids[y, x])
            assert key and key not in features and kinds[key-1] == item["defect_type"]
            component = (ids == key).astype(np.uint8)
            assert cv.connectedComponents(component)[0] == 2
            inside = cv.distanceTransform(component, cv.DIST_L2, cv.DIST_MASK_PRECISE)[y, x]
            features[key] = dict(label=kinds[key-1], mask_pixels=int(component.sum()),
                                 click_interior_px=round(float(inside), 2))
        assert len(features) == len(kinds)
        rows[name] = dict(features=features, native_review=FIELDS[name]["review"],
                          sha256=hashlib.sha256(jpeg.read_bytes()).hexdigest(),
                          mask_sha256=hashlib.sha256(mask_path.read_bytes()).hexdigest())
    assert size < 22 * 1024**2
    template = np.median([images[k] for k in images if not frames[k]], axis=0)
    rng = np.random.default_rng(451)
    predictions = {}
    for name, kinds in frames.items():
        if not kinds:
            continue
        mask = cv.imread(str(ROOT / f"tests/masks/{name}.png"), cv.IMREAD_GRAYSCALE)
        for method, pts in guesses(images[name], template, rng, len(kinds)).items():
            pred = predictions.setdefault(method, {k: [] for k in frames})
            pred[name] = best_labels(pts, kinds, mask)
    results = {key: score(folder, pred) for key, pred in predictions.items()}
    assert all(r["reward"] == 0 and r["reported"] == result["expected"] for r in results.values())
    return dict(asset_bytes=size, oracle=result, nop=nop,
                score_note="All baselines receive true counts per scan and optimal class assignments.",
                baselines=results, fields=rows)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(audit(Path(tmp)), indent=2))
