#!/usr/bin/env python3
"""Offline binary grader for trans-hidden-weave-001."""
import argparse, json, math

EPS = 1e-9
KEYS = {"lane_a", "time_a", "lane_b", "time_b"}

def pairs(items):
    d = {}
    for k, v in items:
        if k in d:
            raise ValueError(f"duplicate key {k!r}")
        d[k] = v
    return d

def const(name):
    raise ValueError(f"non-standard JSON constant {name}")

def num(v):
    return not isinstance(v, bool) and isinstance(v, (int, float)) and math.isfinite(v)

def match(truth, pred, tol):
    """Size of the largest one-to-one matching (augmenting paths)."""
    ok = [[j for j, p in enumerate(pred) if p["lane_a"] == t["lane_a"] and p["lane_b"] == t["lane_b"]
           and abs(p["time_a"] - t["time_a"]) <= tol + EPS and abs(p["time_b"] - t["time_b"]) <= tol + EPS] for t in truth]
    owner = {}
    def place(i, seen):
        for j in ok[i]:
            if j not in seen:
                seen.add(j)
                if j not in owner or place(owner[j], seen):
                    owner[j] = i
                    return True
        return False
    return sum(place(i, set()) for i in range(len(truth)))

def grade(pred_path, gt):
    truth, tol = gt["changes"], gt["time_tolerance_s"]
    with open(pred_path, encoding="utf-8") as fh:
        ans = json.load(fh, object_pairs_hook=pairs, parse_constant=const)
    if not isinstance(ans, dict) or set(ans) != {"changes"}:
        raise ValueError("root must be an object with the single key 'changes'")
    pred = ans["changes"]
    if not isinstance(pred, list) or len(pred) > 500:
        raise ValueError("'changes' must be a list")
    for e in pred:
        if not isinstance(e, dict) or set(e) != KEYS:
            raise ValueError("each entry must have exactly the keys lane_a, time_a, lane_b, time_b")
        if not num(e["time_a"]) or not num(e["time_b"]):
            raise ValueError("times must be finite numbers")
        for k in ("lane_a", "lane_b"):
            if isinstance(e[k], bool) or not isinstance(e[k], int):
                raise ValueError("lanes must be integers")
    hit = match(truth, pred, tol)
    return int(hit == len(truth) == len(pred)), {"matched": hit, "listed": len(pred), "true": len(truth)}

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
