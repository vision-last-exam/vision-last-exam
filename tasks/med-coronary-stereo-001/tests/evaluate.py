#!/usr/bin/env python3
"""Offline deterministic verifier for med-coronary-stereo-001."""
import argparse
import json
from pathlib import Path
import stat


def distinct_pairs(pairs):
    out = {}
    seen_stripped = set()
    for key, value in pairs:
        if not isinstance(key, str):
            raise ValueError("object keys must be strings")
        norm = key.strip()
        if key in out or norm in seen_stripped:
            raise ValueError("duplicate or whitespace-colliding key")
        out[key] = value
        seen_stripped.add(norm)
    return out


def invalid_constant(token):
    raise ValueError(f"non-standard JSON constant not allowed: {token}")


def has_surrogate(text: str) -> bool:
    return any(0xD800 <= ord(ch) <= 0xDFFF for ch in text)


def parse_prediction(path: Path, expected_keys: set[str], expected_vals: set[str]) -> dict[str, str]:
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_size > 65536:
        raise ValueError("expected a regular JSON file up to 64 KiB")
    raw = path.read_text(encoding="utf-8")
    obj = json.loads(raw, object_pairs_hook=distinct_pairs, parse_constant=invalid_constant)
    if not isinstance(obj, dict) or set(obj.keys()) != {"mapping"}:
        raise ValueError("root JSON object must contain only key 'mapping'")
    mp = obj["mapping"]
    if not isinstance(mp, dict):
        raise ValueError("'mapping' must be a JSON object")
    if set(mp.keys()) != expected_keys:
        raise ValueError("mapping keys must match all 10 RAO IDs exactly")
    out = {}
    seen_vals = set()
    for k, v in mp.items():
        if type(v) is not str or has_surrogate(v):
            raise ValueError(f"invalid value type for {k}")
        if v not in expected_vals:
            raise ValueError(f"unknown LAO ID for {k}")
        if v in seen_vals:
            raise ValueError("mapping is not a 1-to-1 bijection (duplicate LAO ID)")
        seen_vals.add(v)
        out[k] = v
    return out


def judge(pred_path: Path, gt: dict) -> dict:
    truth = gt["mapping"]
    expected_keys = set(truth.keys())
    expected_vals = set(truth.values())
    report = {
        "task": "vle/med-coronary-stereo-001",
        "valid_format": False,
        "is_bijection": False,
        "reward": 0,
        "passed": False,
        "correct": 0,
        "total": len(truth),
        "continuous_score": 0.0,
        "per_query": {},
        "error": None,
    }
    try:
        pred = parse_prediction(pred_path, expected_keys, expected_vals)
    except (OSError, UnicodeDecodeError, ValueError, RecursionError, OverflowError) as exc:
        report["error"] = str(exc)[:200]
        return report

    report["valid_format"] = True
    report["is_bijection"] = True
    correct = 0
    for k in sorted(truth.keys()):
        ok = pred[k] == truth[k]
        correct += int(ok)
        report["per_query"][k] = {"pred": pred[k], "gt": truth[k], "ok": ok}

    report["correct"] = correct
    report["continuous_score"] = correct / len(truth)
    report["passed"] = correct == len(truth)
    report["reward"] = int(report["passed"])
    return report


def main() -> None:
    ap = argparse.ArgumentParser()
    for name in ("gt", "pred", "reward", "report"):
        ap.add_argument("--" + name, type=Path, required=True)
    args = ap.parse_args()

    gt = json.loads(args.gt.read_text(encoding="utf-8"), object_pairs_hook=distinct_pairs)
    result = judge(args.pred, gt)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.reward.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(result, indent=2, ensure_ascii=True, allow_nan=False) + "\n", encoding="utf-8")
    args.reward.write_text(f"{result['reward']}\n", encoding="utf-8")
    print(json.dumps({k: result[k] for k in ("reward", "valid_format", "correct", "total", "error")}, ensure_ascii=True))


if __name__ == "__main__":
    main()
