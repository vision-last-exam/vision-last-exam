#!/usr/bin/env python3
"""Deterministic offline verifier for art-mirrorball-code-001."""
import argparse
import json
import re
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
    gt_code = re.sub(r"\s+", "", str(gt_data["code"])).upper()
    report = {
        "task": "vle/art-mirrorball-code-001",
        "gt_code": gt_code,
        "pred_code": None,
        "valid_format": False,
        "exact_match": False,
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
        pred_data = json.loads(raw, object_pairs_hook=unique_keys, parse_constant=reject_constant)
        if type(pred_data) is not dict or set(pred_data.keys()) != {"code"}:
            raise ValueError("JSON must be an object with exactly the key 'code'")
        if not isinstance(pred_data["code"], str):
            raise ValueError("'code' must be a string")
        pred_code = re.sub(r"\s+", "", pred_data["code"]).upper()
        if not re.fullmatch(r"[A-Z0-9]{6}", pred_code):
            raise ValueError("code must contain exactly six alphanumeric characters")
        report["pred_code"] = pred_code
        report["valid_format"] = True
        report["exact_match"] = (pred_code == gt_code)
        report["reward"] = 1 if report["exact_match"] else 0
    except Exception as exc:
        report["error"] = str(exc)[:200]

    args.reward.parent.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.reward.write_text(f"{report['reward']}\n", encoding="utf-8")
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())