"""Author-only checks of the released movie and key. Never writes labels."""

import argparse
import hashlib
import json
from pathlib import Path
import runpy

import cv2
import numpy as np
from scipy.ndimage import binary_closing
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist


ROOT = Path(__file__).resolve().parents[1]
MOVIE = ROOT / "environment/assets/comb.mp4"
# -I does not add the script directory to sys.path. Load only our own builder.
BUILD = runpy.run_path(str(ROOT / "authoring/make.py"))
CUTS, N, T = BUILD["CUTS"], BUILD["LENGTH"], BUILD["QUERY"]


def open_video(path):
    return cv2.VideoCapture(str(path), cv2.CAP_FFMPEG, [cv2.CAP_PROP_N_THREADS, 4])


def originals(native):
    starts = [s for s, _ in CUTS.values()]
    assert BUILD["excerpt"](native, starts, N) == MOVIE.read_bytes()
    # Also verify decode equivalence, not just payload identity. Seeking by
    # time on the source would give wrong frame indices late in the movie.
    indices = {s+i for s in starts for i in range(N)}
    digests = {}
    cap = open_video(native)
    for i in range(max(indices)+1):
        if not cap.grab():
            raise RuntimeError("truncated native movie")
        if i in indices:
            ok, frame = cap.retrieve()
            assert ok
            digests[i] = hashlib.sha256(frame).digest()
    cap.release()
    return digests


def blur(image):
    return cv2.GaussianBlur(image, (0, 0), 4.5)


def maxima(image):
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (35, 35))
    y, x = np.nonzero((image == cv2.dilate(image, kernel)) & (image > 0))
    return np.c_[2*x+.5, 2*y+.5, image[y, x]][np.argsort(-image[y, x])]


def spectrum(frames):
    # Hann periodogram of 24 raw samples, after removal of weighted DC.
    window = np.hanning(24).astype('f')[:, None, None]
    x = frames.astype('f')
    x -= (x*window).sum(0)/window.sum()
    power = abs(np.fft.rfft(window*x, axis=0))**2 * (2/window.sum()**2)
    band, total = blur(power[4:8].sum(0)), blur(power[1:].sum(0))
    return band/(total+10), band, total, power


def inspect_run(clip, row):
    # Annotation-guided cross-check, NOT the solution. Look for a connected
    # episode in and well outside the marked interval, near the marked path.
    a, b, x, y, u, v = row
    left, top = max(0, int(min(x, u)//2)-27), max(0, int(min(y, v)//2)-27)
    area = clip[:, top:int(max(y, v)//2)+28, left:int(max(x, u)//2)+28]
    yy, xx = np.mgrid[:area.shape[1], :area.shape[2]]
    xx, yy = 2*xx + 2*left + .5, 2*yy + 2*top + .5
    samples = []
    for t in range(max(12, int(a)-65), min(N-12, int(b)+66), 3):
        frac, band, total, power = spectrum(area[t-12:t+12])
        f = np.clip((t-a)/(b-a), 0, 1)
        d2 = (xx-x-f*(u-x))**2 + (yy-y-f*(v-y))**2
        weight = np.maximum(band-.27*total, 0)*(d2 < 35**2)
        cx, cy = ((weight*z).sum()/max(1, weight.sum()) for z in (xx, yy))
        peak = 2.5*(power*weight).sum((1, 2)).argmax()
        samples.append([t, cx, cy, frac[d2 <= 30**2].max(), peak, weight.sum()])
    data = np.array(samples)
    high = binary_closing(data[:, 3] >= .35, structure=np.ones(5))
    edges = np.flatnonzero(np.diff(high.astype(int), prepend=0, append=0)).reshape(-1, 2)
    i, j = max(edges, key=lambda pair: pair[1]-pair[0])
    run = data[i:j]
    first, last = run[0, 0], run[-1, 0]
    strong = run[(run[:, 3] > .41) & (run[:, 5] > 10)]
    drift, center = np.polyfit(strong[:, 0]-(first+last)/2, strong[:, 1:3], 1)
    heading = np.degrees(np.arctan2(drift[1], drift[0])) % 360
    return [first, last, *center, heading], np.median(run[:, 4])


def errors(output, key):
    a, b, x, y, angle = np.subtract(output, key)
    return np.array([abs(a), abs(b), np.hypot(x, y), abs((angle+180) % 360-180)])


def audit(archive, native, answer):
    cv2.setNumThreads(1)
    rows = BUILD["annotations"](archive)
    gt = json.loads((ROOT/"tests/gt.json").read_text())
    assert gt == BUILD["ground_truth"](rows)
    events = list(BUILD["events"](rows))
    digests = originals(native) if native else None
    submitted = json.loads(answer.read_text()) if answer else None
    cap = open_video(MOVIE)
    assert cap.get(cv2.CAP_PROP_FPS) == 60
    spectral, solver, query_errors = [], [], []
    motion_hits = down = 0
    print("clip, IDs, median peak Hz, spectral errors: first/last/center/heading")
    for name, (start, _) in CUTS.items():
        clip = np.empty((N, 360, 640), 'uint8')
        for i in range(N):
            ok, frame = cap.read()
            assert ok and frame.shape == (720, 1280, 3)
            if digests is not None:
                assert hashlib.sha256(frame).digest() == digests.pop(start+i)
            small = cv2.resize(frame, (640, 360), interpolation=cv2.INTER_AREA)
            clip[i] = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
        key = np.array(gt[name])
        k = len(key)
        # Full-field check at query: no spatial/time labels used to find peaks.
        peaks = maxima(spectrum(clip[T-12:T+12])[0])
        assert (peaks[:, 2] > .40).sum() == k
        print(name, "peak/next", np.round(peaks[:k+1], 3).tolist())
        group_rows = [(group, row) for tag, group, row in events if tag == name]
        estimate = []
        for _, (a, b, x, y, u, v) in group_rows:
            f = (T-a)/(b-a)
            estimate.append([x+f*(u-x), y+f*(v-y)])
        distances = cdist(estimate, peaks[:k, :2])
        query_errors.extend(distances[linear_sum_assignment(distances)])
        # Weak control: even grant the exact count to a raw-motion detector.
        motion = np.abs(np.diff(clip[T-15:T+16].astype('f'), axis=0)).mean(0)
        xy = maxima(blur(motion))[:k, :2]
        dist = cdist(key[:, 2:4], xy)
        motion_hits += (dist[linear_sum_assignment(dist > 18)] <= 18).sum()
        down += (abs(key[:, 4]-90) <= 18).sum()
        if submitted is not None:
            ans = np.array(submitted[name])
            assert len(ans) == k
            ii, jj = linear_sum_assignment(cdist(key[:, 2:4], ans[:, 2:4]))
            solver.extend(errors(ans[j], key[i]) for i, j in zip(ii, jj))
        for ref, (group, row) in zip(key, group_rows, strict=True):
            obs, hz = inspect_run(clip, row)
            assert obs[0] < T < obs[1]
            spectral.append(errors(obs, ref))
            print(name, group, hz, spectral[-1].round(2))
    assert not cap.read()[0] and not digests
    cap.release()
    if native:
        print("Pixel-identical native frames:", N*len(CUTS))
    print("Peak to interpolated position at query, median/max px:",
          np.percentile(query_errors, [50, 100]).round(2))
    print("True-count motion localizations:", motion_hits, "Always-down headings:", down)
    for name, values in (("Spectral", spectral), ("Solver", solver)):
        if values:
            print(name, "median / max", np.percentile(values, [50, 100], axis=0).round(2))
            assert np.all(np.array(values) <= [20, 20, 18, 18])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="publisher's Ground_truth.zip")
    parser.add_argument("--native", type=Path, help="also compare all decoded source samples")
    parser.add_argument("--answer", type=Path, help="also measure a local solve.sh result")
    args = parser.parse_args()
    audit(args.archive, args.native, args.answer)
