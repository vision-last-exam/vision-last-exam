#!/usr/bin/env python3
"""Verifier for geo-hyperspectral-curve-count-001 (Harbor 1.4 strict binary reward)."""
import argparse
import json
from pathlib import Path

TASK = "geo-hyperspectral-curve-count-001"


def _reject_constant(c):
    raise ValueError(f"non-finite constant: {c}")


def _reject_dup_keys(pairs):
    d = {}
    for k, v in pairs:
        if k in d:
            raise ValueError(f"duplicate key: {k}")
        d[k] = v
    return d


def load_strict(path):
    text = path.read_text(encoding="utf-8")
    if not text.strip():
        raise ValueError("empty JSON file")
    return json.loads(
        text,
        parse_constant=_reject_constant,
        object_pairs_hook=_reject_dup_keys,
    )


def check_key_collisions(obj):
    if isinstance(obj, dict):
        seen = set()
        for k, v in obj.items():
            if not isinstance(k, str):
                raise ValueError("non-string key")
            nk = "".join(k.split())
            if nk in seen:
                raise ValueError(f"whitespace-collapsed key conflict: {k!r}")
            seen.add(nk)
            check_key_collisions(v)
    elif isinstance(obj, list):
        for v in obj:
            check_key_collisions(v)


def write_outputs(reward, report, reward_path, report_path):
    reward_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    reward_path.write_text(f"{int(bool(reward))}\n", encoding="utf-8")
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


def fail(reason, reward_path, report_path):
    write_outputs(
        0,
        {"task": TASK, "reward": 0, "continuous_score": 0.0, "error": reason},
        reward_path, report_path,
    )
    print(f"FAIL: {reason}")


def compare(gt, pred):
    if not isinstance(pred, dict) or set(pred.keys()) != {"num_classes", "counts"}:
        raise ValueError("top-level JSON must have exactly 'num_classes' and 'counts'")
    nc = pred["num_classes"]
    if isinstance(nc, bool) or not isinstance(nc, int):
        raise ValueError("'num_classes' must be an integer")
    counts = pred["counts"]
    if not isinstance(counts, dict):
        raise ValueError("'counts' must be an object")
    check_key_collisions(counts)

    ref = gt["counts"]
    allowed = set(gt["candidate_classes"])
    if set(counts.keys()) != set(ref.keys()):
        raise ValueError("count key mismatch")
    if nc != len(counts):
        raise ValueError("'num_classes' does not match number of count entries")
    per_class = {}
    for cid in sorted(ref):
        v = counts[cid]
        if cid not in allowed:
            raise ValueError(f"invalid class id: {cid}")
        if isinstance(v, bool) or not isinstance(v, int):
            raise ValueError(f"count for {cid} must be an integer")
        per_class[cid] = {"prediction": v, "reference": ref[cid], "pass": v == ref[cid]}
    passed = sum(1 for x in per_class.values() if x["pass"])
    reward = 1 if passed == len(ref) else 0
    report = {
        "task": TASK,
        "reward": reward,
        "continuous_score": round(passed / len(ref), 4) if ref else 0.0,
        "pass_count": passed,
        "total_classes": len(ref),
        "num_classes": nc,
        "per_class": per_class,
    }
    return reward, report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--gt", required=True)
    parser.add_argument("--pred", required=True)
    parser.add_argument("--reward", required=True)
    parser.add_argument("--report", required=True)
    args = parser.parse_args()

    reward_path, report_path = Path(args.reward), Path(args.report)
    try:
        if not Path(args.pred).is_file():
            raise ValueError(f"prediction file not found: {args.pred}")
        gt = load_strict(Path(args.gt))
        pred = load_strict(Path(args.pred))
        check_key_collisions(gt)
        reward, report = compare(gt, pred)
        write_outputs(reward, report, reward_path, report_path)
        print(f"pass={report['pass_count']}/{report['total_classes']} -> reward={reward}")
    except Exception as exc:
        fail(f"Malformed prediction: {exc}", reward_path, report_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
