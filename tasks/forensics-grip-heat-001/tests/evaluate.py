"""Deterministic, binary scoring for a single UTF-8 JSON object."""
import hashlib
import json
import math
import os
from decimal import Decimal, localcontext
from pathlib import Path

HERE = Path(__file__).resolve().parent


def unique(items):
    result = {}
    for key, value in items:
        if not key or key != key.strip() or key in result:
            raise ValueError("Invalid object key")
        result[key] = value
    return result


def number(token):
    value = Decimal(token)
    if not value.is_finite():
        raise ValueError("Non-finite number")
    return value


def load(path):
    if path.stat().st_size > 8 * 1024 * 1024:
        raise ValueError("Excessive input")
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique,
                      parse_int=number, parse_float=number, parse_constant=number)


def surface_centi_mm(folder, name):
    """Read the original public samples. Keep every coordinate in 0.01 mm units."""
    import cv2
    import numpy as np

    expected = json.loads((HERE / "depth_hashes.json").read_text())
    points = []
    for k, axis in enumerate("xyz"):
        for side in "pn":
            key = f"{name}/{axis}{side}_z.png"
            raw = (folder / key).read_bytes()
            if hashlib.sha256(raw).hexdigest() != expected[key]:
                raise ValueError("altered depth map")
            depth = cv2.imdecode(np.frombuffer(raw, dtype=np.uint8), -1)
            row, col = np.nonzero(depth)
            xyz = np.empty((row.size, 3), dtype=np.int32)
            xyz[:, k] = depth[row, col].astype(np.int32) - 32768
            xyz[:, (k+1) % 3] = col * 100 - 12750
            xyz[:, (k+2) % 3] = 12750 - row * 100
            points.append(xyz)
    return np.concatenate(points)


def squared(p, q):
    return sum((x - y)**2 for x, y in zip(p, q))


def surface_test(points, tips):
    """The five nearest squared distances must sum to at least 5 mm²."""
    import numpy as np

    # One distance over sqrt(5) mm already suffices. A 3 mm box contains
    # all points that could affect the decision. Compare inside it in Decimal.
    total = Decimal(0)
    for tip in tips:
        centre = np.array([float(x) * 100 for x in tip])
        near = points[(np.abs(points - centre) <= 300).all(axis=1)]
        if not len(near):
            return True
        total += min(squared(tip, [Decimal(int(t)) / 100 for t in sample])
                     for sample in near)
        if total >= 5:
            return True
    return False


def pair_error(tips, truth):
    return max(abs(squared(tips[i], tips[j]).sqrt() - squared(truth[i], truth[j]).sqrt())
               for i in range(5) for j in range(i))


def compare(pred, gold, assets):
    if gold["set"] != pred["set"]:
        return 0, {"status": "wrong set"}
    dd, gaps = [], []
    for name, truth in gold.items():
        if name == "set":
            continue
        tips = pred[name]
        if type(tips) is not list or len(tips) != 5:
            return 0, {"status": "missing fingertips"}
        for point, target in zip(tips, truth):
            if (type(point) is not list or len(point) != 3 or
                    any(type(v) is not Decimal or abs(v) > 300 for v in point)):
                return 0, {"status": "invalid 3D point"}
            dd.append(squared(point, target))
        gaps.append(pair_error(tips, truth))

    location_ok = max(dd) <= 20**2 and sum(dd) <= len(dd)*12**2
    shape_ok = max(gaps) <= Decimal("1.75")
    surface_ok = all(surface_test(surface_centi_mm(assets, name), pred[name])
                     for name in gold if name != "set")
    return int(location_ok and shape_ok and surface_ok), {
        "correct_set": True, "max": math.sqrt(max(dd)),
        "rms": math.sqrt(sum(dd) / len(dd)), "pair_max_mm": float(max(gaps)),
        "location_ok": location_ok, "shape_ok": shape_ok, "surface_ok": surface_ok,
    }


def grade(path, assets=None):
    pred = load(path)
    gold = load(HERE / "gt.json")
    if type(pred) is not dict or pred.keys() != gold.keys():
        return 0, {"status": "schema"}
    if assets is None:
        assets = HERE.parent / "environment" / "assets"
    with localcontext() as ctx:
        ctx.prec = 180
        return compare(pred, gold, assets)


def main():
    workspace = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
    directory = Path(os.environ.get("VLE_LOG_DIR", "/logs/verifier"))
    directory.mkdir(exist_ok=True, parents=True)
    try:
        reward, detail = grade(workspace / "answer.json", workspace)
    except Exception:
        reward, detail = 0, {"status": "missing or invalid answer"}
    (directory / "report.json").write_text(json.dumps(dict(reward=reward, **detail)) + "\n", encoding="utf-8")
    (directory / "reward.txt").write_text(str(reward) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
