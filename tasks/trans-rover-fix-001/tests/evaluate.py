#!/usr/bin/env python3
"""Offline binary grader for trans-rover-fix-001."""
import argparse, json, math

EPS = 1e-9

def pairs(items):
    d = {}
    for k, v in items:
        if k in d:
            raise ValueError(f"duplicate key {k!r}")
        d[k] = v
    return d

def const(name):
    raise ValueError(f"non-standard JSON constant {name}")

def grade(pred_path, gt):
    truth, tol = gt["stops"], gt["tolerance_px"]
    with open(pred_path, encoding="utf-8") as fh:
        ans = json.load(fh, object_pairs_hook=pairs, parse_constant=const)
    if not isinstance(ans, dict) or set(ans) != {"stops"}:
        raise ValueError("root must be an object with the single key 'stops'")
    st = ans["stops"]
    if not isinstance(st, dict) or set(st) != set(truth):
        raise ValueError("'stops' must have exactly the keys stop_01 to stop_12")
    err = {}
    for k in sorted(truth):
        v = st[k]
        if not isinstance(v, list) or len(v) != 2 or any(isinstance(c, bool) or not isinstance(c, (int, float)) or not math.isfinite(c) for c in v):
            raise ValueError(f"value for {k} is not a list of two finite numbers")
        err[k] = math.hypot(v[0] - truth[k][0], v[1] - truth[k][1])
    hit = {k: d <= tol + EPS for k, d in err.items()}
    return int(all(hit.values())), {"errors_px": err, "within_tolerance": sum(hit.values()), "total": len(hit)}

def main():
    ap = argparse.ArgumentParser()
    for a in ("--gt", "--pred", "--reward", "--report"):
        ap.add_argument(a, required=True)
    a = ap.parse_args()
    with open(a.gt, encoding="utf-8") as fh:
        gt = json.load(fh)
    try:
        reward, rep = grade(a.pred, gt)
    except Exception as e:  # malformed or missing answers score 0
        reward, rep = 0, {"error": f"{type(e).__name__}: {e}"[:300]}
    rep["reward"] = reward
    with open(a.report, "w", encoding="utf-8") as fh:
        json.dump(rep, fh, indent=2)
    with open(a.reward, "w", encoding="utf-8") as fh:
        fh.write(str(reward))
    print(json.dumps(rep))

if __name__ == "__main__":
    main()
