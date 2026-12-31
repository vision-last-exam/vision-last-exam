#!/usr/bin/env python3
"""Offline deterministic verifier for bio-swine-pen-track-001."""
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


def parse_prediction(path: Path, gt: dict) -> dict[str, dict[str, str]]:
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_size > 65536:
        raise ValueError("expected a regular JSON file up to 64 KiB")
    raw = path.read_text(encoding="utf-8")
    obj = json.loads(raw, object_pairs_hook=distinct_pairs, parse_constant=invalid_constant)
    if not isinstance(obj, dict) or set(obj.keys()) != set(gt.keys()):
        raise ValueError("root JSON object must contain exactly keys 'clip_a' and 'clip_b'")
    parsed = {}
    for cid, gmap in gt.items():
        pmap = obj[cid]
        if not isinstance(pmap, dict):
            raise ValueError(f"'{cid}' must be a JSON object")
        expected_keys = set(gmap.keys())
        expected_vals = set(gmap.values())
        if set(pmap.keys()) != expected_keys:
            raise ValueError(f"'{cid}' keys must match all start marker IDs exactly")
        seen_vals = set()
        clean_map = {}
        for k, v in pmap.items():
            if type(v) is not str or has_surrogate(v):
                raise ValueError(f"invalid value type for {cid}.{k}")
            if v not in expected_vals:
                raise ValueError(f"unknown end marker ID for {cid}.{k}")
            if v in seen_vals:
                raise ValueError(f"'{cid}' is not a 1-to-1 bijection (duplicate end marker ID)")
            seen_vals.add(v)
            clean_map[k] = v
        parsed[cid] = clean_map
    return parsed


def judge(pred_path: Path, gt: dict) -> dict:
    total = sum(len(v) for v in gt.values())
    report = {
        "task": "vle/bio-swine-pen-track-001",
        "valid_format": False,
        "is_bijection": False,
        "reward": 0,
        "passed": False,
        "correct": 0,
        "total": total,
        "continuous_score": 0.0,
        "clips": {},
        "error": None,
    }
    try:
        pred = parse_prediction(pred_path, gt)
    except (OSError, UnicodeDecodeError, ValueError, RecursionError, OverflowError) as exc:
        report["error"] = str(exc)[:200]
        return report

    report["valid_format"] = True
    report["is_bijection"] = True
    correct = 0
    for cid in sorted(gt.keys()):
        gmap = gt[cid]
        pmap = pred[cid]
        c_ok = sum(1 for k, v in gmap.items() if pmap[k] == v)
        correct += c_ok
        report["clips"][cid] = {
            "bijection": True,
            "correct": c_ok,
            "total": len(gmap),
            "wrong": {
                k: {"pred": pmap[k], "gt": v}
                for k, v in sorted(gmap.items())
                if pmap[k] != v
            },
        }

    report["correct"] = correct
    report["continuous_score"] = correct / total if total else 0.0
    report["passed"] = correct == total and total > 0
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
