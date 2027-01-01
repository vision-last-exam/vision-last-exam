#!/usr/bin/env python3
"""Binary verifier for geo-new-crater-001.

answer.json: {"pair_01": [x, y], ..., "pair_10": [x, y]} in pixels of the "after" image.
A position is correct if its Euclidean distance to the reference centre is <= 8 pixels.
Reward 1 iff all ten positions are correct. Malformed input -> reward 0, exit 0.
"""
import argparse
import json
import math


def no_duplicate_keys(pairs):
    out, seen = {}, set()
    for k, v in pairs:
        ks = k.strip()
        if ks in seen:
            raise ValueError(f"duplicate key: {k!r}")
        seen.add(ks)
        out[k] = v
    return out


def reject_constant(name):
    raise ValueError(f"non-finite number: {name}")


def judge(pred_path, gt, report):
    tol = gt["tolerance_px"]
    ref = gt["pairs"]
    with open(pred_path, encoding="utf-8") as f:
        pred = json.load(f, object_pairs_hook=no_duplicate_keys, parse_constant=reject_constant)
    if not isinstance(pred, dict) or set(pred) != set(ref):
        raise ValueError("answer must be an object with exactly the keys pair_01 ... pair_10")
    ok = True
    for k in sorted(ref):
        v = pred[k]
        if not (isinstance(v, list) and len(v) == 2 and all(type(c) in (int, float) for c in v)):
            raise ValueError(f"{k}: value must be a list of two numbers")
        if not all(abs(c) <= 1e6 for c in v):  # also stops 1e999, which json reads as inf
            raise ValueError(f"{k}: value out of range")
        d = math.hypot(v[0] - ref[k]["xy"][0], v[1] - ref[k]["xy"][1])
        good = d <= tol
        report["per_pair"][k] = {"distance_px": round(d, 3), "correct": good}
        ok = ok and good
    report["num_correct"] = sum(p["correct"] for p in report["per_pair"].values())
    return 1 if ok else 0


def main():
    ap = argparse.ArgumentParser()
    for name in ("--gt", "--pred", "--reward", "--report"):
        ap.add_argument(name, required=True)
    a = ap.parse_args()
    with open(a.gt, encoding="utf-8") as f:
        gt = json.load(f)
    report = {"task": "vle/geo-new-crater-001", "tolerance_px": gt["tolerance_px"], "per_pair": {}}
    try:
        reward = judge(a.pred, gt, report)
    except Exception as e:  # malformed answer
        reward = 0
        report["error"] = str(e)[:300]
    report["reward"] = reward
    with open(a.reward, "w") as f:
        f.write(f"{reward}\n")
    with open(a.report, "w") as f:
        json.dump(report, f, indent=2)


if __name__ == "__main__":
    main()
