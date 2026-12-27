#!/usr/bin/env python3
"""Deterministic offline verifier for phys-thinfilm-code-001."""
import argparse
import json
import math
import stat
from pathlib import Path


def unique_keys(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("duplicate JSON key")
        obj[key] = value
    return obj


def reject_constant(token):
    raise ValueError(f"non-finite JSON constant: {token}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--gt", required=True, type=Path)
    parser.add_argument("--pred", required=True, type=Path)
    parser.add_argument("--reward", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    args = parser.parse_args()

    gt_data = json.loads(args.gt.read_text(encoding="utf-8"))
    gt_code = str(gt_data["code"]).strip()
    report = {
        "task": "vle/phys-thinfilm-code-001",
        "gt_code": gt_code,
        "pred_code": None,
        "valid_format": False,
        "exact_match": False,
        "continuous_score": 0.0,
        "reward": 0,
        "error": None,
    }

    try:
        st = args.pred.lstat()
        if not stat.S_ISREG(st.st_mode):
            raise ValueError("prediction is not a regular file")
        if st.st_size > 16384:
            raise ValueError("prediction exceeds 16 KiB")
        raw = args.pred.read_bytes().decode("utf-8-sig")
        pred_data = json.loads(
            raw,
            object_pairs_hook=unique_keys,
            parse_constant=reject_constant,
        )
        if type(pred_data) is not dict or set(pred_data.keys()) != {"code"}:
            raise ValueError("JSON must be an object with exactly the key 'code'")
        pred_raw = pred_data["code"]
        if not isinstance(pred_raw, str):
            raise ValueError("'code' must be a string")
        pred_code = pred_raw.strip()
        report["pred_code"] = pred_code
        report["valid_format"] = True
        matches = sum(1 for a, b in zip(gt_code, pred_code) if a == b)
        report["continuous_score"] = round(matches / max(1, len(gt_code)), 6)
        report["exact_match"] = (pred_code == gt_code)
        report["reward"] = 1 if report["exact_match"] else 0
    except Exception as exc:  # malformed input must still exit 0 with reward 0
        report["error"] = str(exc)[:200]

    args.reward.parent.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.reward.write_text(f"{report['reward']}\n", encoding="utf-8")
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())