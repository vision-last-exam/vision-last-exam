#!/usr/bin/env python3
"""Reward 1 iff every start position lies within the tolerance of the recorded pen position."""
import argparse, json, math
from pathlib import Path


def no_const(x):
    raise ValueError(f"non-standard constant {x}")


def no_dup(pairs):
    d = {}
    for k, v in pairs:
        if k in d:
            raise ValueError(f"duplicate key {k}")
        d[k] = v
    return d


def number(v):
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return False
    try:
        return math.isfinite(float(v))
    except OverflowError:
        return False


def judge(gt, path):
    ans, tol = gt["answers"], gt["tolerance_px"]
    rep = {"task_id": gt["task_id"], "total": len(ans), "correct": 0, "reward": 0}
    try:
        pred = json.loads(Path(path).read_text(encoding="utf-8"), parse_constant=no_const, object_pairs_hook=no_dup)
    except Exception as e:
        rep["error"] = f"cannot read answer.json: {type(e).__name__}"
        return rep
    if not isinstance(pred, dict) or set(pred) != set(ans):
        rep["error"] = "answer must be an object with exactly the required keys"
        return rep
    for k, t in ans.items():
        p = pred[k]
        if isinstance(p, list) and len(p) == 2 and all(map(number, p)):
            rep["correct"] += math.hypot(float(p[0]) - t[0], float(p[1]) - t[1]) <= tol
    rep["reward"] = int(rep["correct"] == len(ans))
    return rep


def main():
    ap = argparse.ArgumentParser()
    for a in ("--gt", "--pred", "--reward", "--report"):
        ap.add_argument(a, required=True)
    a = ap.parse_args()
    rep = judge(json.loads(Path(a.gt).read_text(encoding="utf-8")), a.pred)
    Path(a.reward).write_text(f"{rep['reward']}\n", encoding="utf-8")
    Path(a.report).write_text(json.dumps(rep, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
