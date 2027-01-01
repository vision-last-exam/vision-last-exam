import argparse
import json
import pathlib

p = argparse.ArgumentParser()
for k in ("gt", "pred", "reward", "report"):
    p.add_argument("--" + k, required=True)
a = p.parse_args()
gt = json.loads(pathlib.Path(a.gt).read_text())


def unique(pairs):
    d = {}
    for k, v in pairs:
        if k in d:
            raise ValueError("duplicate key")
        d[k] = v
    return d


def pixels(rects, w, h):
    if type(rects) is not list or len(rects) > 3:
        raise ValueError("expected zero to three redaction boxes")
    marked = set()
    for rect in rects:
        if (
            type(rect) is not list
            or len(rect) != 4
            or any(type(v) is not int for v in rect)
        ):
            raise ValueError("invalid rectangle")
        l, t, r, b = rect
        if not (0 <= l < r <= w and 0 <= t < b <= h):
            raise ValueError("rectangle outside native bounds")
        marked.update((x, y) for x in range(l, r) for y in range(t, b))
    return marked


def compare_radiance(g, q):
    import base64

    import numpy as np

    # Each visible shared sample is counted once per detached crop.
    occupied = {}
    views = {}
    for name, rects in gt["redactions"].items():
        key = name[:-4]
        if key in gt["overlaps"]:
            a = gt["overlaps"][key]
            root = (
                a["frame"]
                + ("_0" if a["frame"].startswith("clip") else "")
                + "_"
                + a["root"]
            )
            x, y = a["dx"], a["dy"]
        else:
            root, x, y, a = key, 0, 0, gt["positioned_sizes"][name]
        w, h = a["width"], a["height"]
        valid = np.ones((h, w), bool)
        for l, t, r, b in rects:
            valid[t:b, l:r] = False
        entries = [(root, int(j) + x, int(i) + y) for i, j in zip(*np.where(valid))]
        for point in entries:
            occupied[point] = occupied.get(point, 0) + 1
        views[key] = (h, w, valid, entries)
    n = 0
    squared = 0.0
    for key in g:
        h, w, valid, points = views[key]
        if type(q[key]) is not str:
            raise ValueError("expected base64 string")
        data = base64.b64decode(q[key], validate=True)
        if len(data) != 2 * h * w:
            raise ValueError("wrong radiance length")
        a = np.frombuffer(data, dtype="<u2").reshape(h, w) / 256.0
        if a.max() > 255:
            raise ValueError("invalid intensity")
        selected = np.array([occupied[k] >= 2 for k in points], dtype=bool)
        original = np.frombuffer(base64.b64decode(g[key]), dtype=np.uint8).reshape(h, w)
        diff = (a - original)[valid][selected]
        n += diff.size
        squared += float(diff @ diff)
    mse = squared / n
    report["samples"] = n
    report["rmse"] = mse**0.5
    report["psnr_db"] = float(10 * np.log10(255**2 / mse)) if mse else "infinite"
    return int(mse <= 255**2 * 10 ** (-5.9))


def compare(g, q):
    if type(g) is not type(q):
        raise ValueError("wrong type")
    if type(g) is dict:
        if set(q) != set(g):
            raise ValueError("wrong keys")
        if g is gt["radiance"]:
            return compare_radiance(g, q)
        if g is gt["mask_owners"]:
            for values in q.values():
                if (
                    type(values) is not list
                    or not all(type(v) is str for v in values)
                    or len(values) != len(set(values))
                ):
                    raise ValueError("expected distinct mask owners")
            return sum(sorted(q[k]) == v for k, v in g.items())
        if g is gt["redactions"]:
            correct = 0
            for k in g:
                dims = gt["positioned_sizes"].get(k) or gt["overlaps"][k[:-4]]
                w, h = dims["width"], dims["height"]
                wrong = len(pixels(g[k], w, h) ^ pixels(q[k], w, h))
                correct += int(wrong <= 8)
            return correct
        return sum(compare(g[k], q[k]) for k in g)
    if type(g) in (str, int):
        return int(g == q)
    raise ValueError("unexpected schema")


total = 1 + sum(compare(v, v) for k, v in gt.items() if k != "radiance")
report = {"passed": False, "matched": 0, "total": total}
try:
    q = json.loads(pathlib.Path(a.pred).read_text(), object_pairs_hook=unique)
    report["matched"] = compare(gt, q)
    report["passed"] = report["matched"] == total
except (OSError, ValueError, TypeError, KeyError, RecursionError, OverflowError) as e:
    report["error"] = str(e)
pathlib.Path(a.reward).write_text(str(int(report["passed"])) + "\n")
pathlib.Path(a.report).write_text(json.dumps(report) + "\n")
print(report)
