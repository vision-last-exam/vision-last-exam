"""Read the moving cloth edge. Manual input marks the feed strand and three gestures."""
import json
import os
from pathlib import Path

import cv2 as cv
import numpy as np
from scipy.ndimage import gaussian_filter1d

cv.setNumThreads(1)
WORK = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
NOTES = json.loads(Path(__file__).with_name("visual.json").read_text())


def stream(path):
    cap = cv.VideoCapture(str(path), cv.CAP_FFMPEG, [cv.CAP_PROP_N_THREADS, 1])
    while True:
        ok, image = cap.read()
        if not ok:
            break
        yield image
    cap.release()


def fell(im):
    """Locate the growing teal wedge and fit the seam at its foot."""
    blue, green, red = im[250:855, 865:1430].astype(np.int16).transpose(2, 0, 1)
    mask = ((blue > red) & (green-red > 8) & (green > 57)).astype(np.uint8)
    n, labels, stats, _ = cv.connectedComponentsWithStats(mask)
    if n < 2:
        return
    j = 1 + np.argmax(stats[1:, 4])
    x, y, w, _, area = stats[j]
    if area < 3100 or w < 122:
        return
    yy, xx = np.where(labels == j)
    yy, xx = yy-y, xx-x
    xs = np.unique(xx)
    bottom = np.array([yy[xx == i].max() for i in xs])
    top = np.array([yy[xx == i].min() for i in xs])
    use = (xs > w*.10) & (xs < w*.87)
    slope, intercept = np.polyfit(xs[use], bottom[use], 1)
    flat = (xs > w*.07) & (xs < w*.24)
    rough = np.median((slope*xs+intercept-top)[flat])
    return x+865, y+250, w, slope, intercept, rough


def section(im, shape):
    """Subpixel red transitions give crest, foundation seam and lower edge."""
    x, y, w, slope, intercept, rough = shape
    if not 20 <= rough <= 100:
        return
    t = np.arange(14, 53)
    d = np.arange(-82, 42)
    u = x+t[None, :]-slope*d[:, None]
    v = y+intercept+slope*t[None, :]+d[:, None]
    cut = cv.remap(im, u.astype('f'), v.astype('f'), cv.INTER_CUBIC)
    gradient = np.gradient(gaussian_filter1d(cut[:, :, 2].astype(float).mean(axis=1), 1))

    def locate(lo, hi, sign):
        idx = np.flatnonzero((d >= lo) & (d < hi))
        best = idx[np.argmax(sign*gradient[idx])]
        window = np.arange(best-3, best+4)
        return np.average(d[window], weights=1e-8+np.maximum(sign*gradient[window], 0))

    seam = locate(-6, 8, 1)
    edge = locate(11, 33, -1)
    crest = locate(-rough-8, -rough+8, -1)
    base = edge-seam
    if 12 <= base <= 30:
        return (seam-crest)/base, (seam-crest)/w


def observations(root, transform=lambda im: im):
    data = {}
    for path in sorted(root.glob("?.mp4")):
        key = path.stem
        side = None
        measures = []
        for i, frame in enumerate(stream(path)):
            im = transform(frame)
            shape = fell(im)
            if shape is None:
                continue
            if key in NOTES["feed"]:
                hit, u, v = NOTES["feed"][key]
                if i == hit:
                    dx = u - (shape[0]+shape[2]/2)
                    assert abs(dx) > 120 and abs(v-shape[1]) < 300
                    side = "left" if dx < 0 else "right"
            read = section(im, shape)
            if read is not None:
                measures.append([i, *read])
        if side is None:
            side = NOTES["motions"][key]
        data[key] = [side, measures]
    return data


def reconstruct(data, loop=True):
    height = {k: float(np.median([r[1] for r in rows])) for k, (_, rows) in data.items()}
    groups = {}
    for key, (role, _) in data.items():
        groups.setdefault(role, []).append(key)
    left, right = [sorted(groups[side], key=height.get) for side in ("left", "right")]
    # Corroborate the short run in which the dangling loop has swept to the
    # right of the tuft but the white bobbin still stands upright. Its bend
    # climbs relative to the two lower strings. This breaks near-ties caused
    # by scale error on successive turns of the same width.
    if loop:
        def depth(key):
            _, _, bottom, a, b = NOTES["bend"][key]
            return (bottom-a)/(b-a)
        for row in (left, right):
            slots = [i for i, key in enumerate(row) if key in NOTES["bend"]]
            keys = sorted((row[i] for i in slots), key=depth, reverse=True)
            for i, key in zip(slots, keys):
                row[i] = key
    handoff, = groups["lifts scraper, then passes bobbin between hands"]
    slack, = groups["pulls slack from left margin and lowers bobbin"]
    rest, = groups["parks scraper; green bobbin by lower tie"]
    # Pair the two hand positions at each level. The final rest interrupts the cycle.
    line = [s for pair in zip(left, right+[rest], strict=True) for s in pair]
    # In both short handling views the tool sits low on the cream foundation.
    # X has its own placement, already witnessed, and is known to be 12th.
    # Match by local cloth height among the possible earlier outward moves.
    h = (height[handoff]+height[slack])/2
    eligible = right[:right.index("X")]
    place = line.index(min(eligible, key=lambda s: abs(h-height[s])))
    line[place:place] = [handoff, slack]
    assert line[11] == "X"
    return line


if __name__ == "__main__":
    order = reconstruct(observations(WORK))
    order.remove("X")
    (WORK / "answer.json").write_text(json.dumps({"order": order})+"\n")
