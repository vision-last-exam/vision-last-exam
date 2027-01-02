#!/usr/bin/env python3
"""Offline binary grader for trans-crash-underbody-001."""
import argparse, json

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
    truth = gt["matches"]
    with open(pred_path, encoding="utf-8") as fh:
        ans = json.load(fh, object_pairs_hook=pairs, parse_constant=const)
    if not isinstance(ans, dict) or set(ans) != {"matches"}:
        raise ValueError("root must be an object with the single key 'matches'")
    m = ans["matches"]
    if not isinstance(m, dict) or set(m) != set(truth):
        raise ValueError("'matches' must have exactly the keys under_01 to under_27")
    if any(not isinstance(v, str) for v in m.values()) or sorted(m.values()) != sorted(truth.values()):
        raise ValueError("values must be car_01 to car_27, each used exactly once")
    wrong = [k for k in sorted(truth) if m[k] != truth[k]]
    return int(not wrong), {"correct": len(truth) - len(wrong), "total": len(truth), "wrong": wrong}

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
