"""Binary offline verifier. Malformed submissions receive zero."""
import json
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent


def unique(pairs):
    result = {}
    for key, value in pairs:
        if not key or key != key.strip() or key in result:
            raise ValueError("invalid or repeated key")
        result[key] = value
    return result


def reject(token):
    raise ValueError("non-standard numeric constant")


def load(path):
    if path.stat().st_size > 2**20:
        raise ValueError("file too large")
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique,
                      parse_constant=reject)


def grade(path):
    pred = load(path)
    gold = load(HERE / "gt.json")
    if type(pred) is not dict or pred.keys() != gold.keys():
        return 0, {"status": "incorrect keys"}
    a = pred["probe"]
    if (type(a) is not list or len(a) != 2 or
            any(type(p) is not list or len(p) != 3 or
                any(type(x) is not int or not 0 <= x < n
                    for x, n in zip(p, (478, 478, 380))) for p in a)):
        return 0, {"status": "expected two in-grid integer triples"}
    report = measure(a, gold["probe"])
    return report.pop("reward"), report


def measure(pair, optimum):
    import numpy as np
    pitch = .228093852

    def squared(ab):
        return sum((x-y)**2 for x, y in zip(*ab))

    # Compare sqrt(s) <= sqrt(t)+6 without rounding a length.
    s, t = sorted((squared(pair), squared(optimum)), reverse=True)
    length_ok = s-t <= 36 or (s-t-36)**2 <= 144*t
    xyz = np.linspace(*pair, 513, dtype=np.float64)
    with np.load(HERE / "clearance.npz", allow_pickle=False) as atlas:
        field, origin = atlas["d2"], atlas["origin_xyz"]
    local = xyz - origin
    lo = np.floor(local).astype(int)
    weight = local-lo
    r = np.zeros(513)
    for bit in np.ndindex(2, 2, 2):
        pos = lo + bit
        valid = ((pos >= 0) & (pos < field.shape[::-1])).all(axis=1)
        w = np.prod(np.where(bit, weight, 1-weight), axis=1)
        ix, iy, iz = pos[valid].T
        r[valid] += w[valid] * np.sqrt(field[iz, iy, ix].astype(float))
    bad = r * pitch < .40
    return {"reward": int(length_ok and not bad.any()),
            "length_mm": squared(pair)**.5 * pitch,
            "optimal_mm": squared(optimum)**.5 * pitch,
            "min_clearance_mm": float(r.min()*pitch),
            "below_allowance": int(bad.sum()),
            "length_ok": length_ok}


def main():
    workspace = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
    logs = Path(os.environ.get("VLE_LOG_DIR", "/logs/verifier"))
    logs.mkdir(exist_ok=True, parents=True)
    try:
        reward, detail = grade(workspace / "answer.json")
    except Exception:
        reward, detail = 0, {"status": "missing or invalid answer"}
    (logs / "reward.txt").write_text(str(reward) + "\n", encoding="utf-8")
    report = dict(reward=reward, **detail)
    (logs / "report.json").write_text(json.dumps(report) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
