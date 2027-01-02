#!/usr/bin/env python3
"""Verifier for geo-hyperspectral-landcover-001 (Harbor 1.4 strict binary reward)."""
import argparse
import json
from pathlib import Path

TASK = "geo-hyperspectral-landcover-001"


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
        reward_path,
        report_path,
    )
    print(f"FAIL: {reason}")


def compare(gt, pred):
    if not isinstance(pred, dict) or set(pred.keys()) != {"units"}:
        raise ValueError("top-level JSON must have exactly 'units'")
    units = pred["units"]
    if not isinstance(units, dict):
        raise ValueError("'units' must be an object")
    check_key_collisions(units)

    ref = gt["units"]
    allowed = set(gt["classes"])
    if set(units.keys()) != set(ref.keys()):
        raise ValueError("unit key mismatch")
    per_unit = {}
    for uid in sorted(ref):
        v = units[uid]
        if not isinstance(v, str) or v not in allowed:
            raise ValueError(f"invalid class label in unit {uid}: {v!r}")
        per_unit[uid] = {"prediction": v, "reference": ref[uid], "pass": v == ref[uid]}
    passed = sum(1 for x in per_unit.values() if x["pass"])
    reward = 1 if passed == len(ref) else 0
    report = {
        "task": TASK,
        "reward": reward,
        "continuous_score": round(passed / len(ref), 4) if ref else 0.0,
        "pass_count": passed,
        "total_units": len(ref),
        "per_unit": per_unit,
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
        print(f"pass={report['pass_count']}/{report['total_units']} -> reward={reward}")
    except Exception as exc:
        fail(f"Malformed prediction: {exc}", reward_path, report_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
