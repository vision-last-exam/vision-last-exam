#!/usr/bin/env python3
"""Strict deterministic verifier for art-jacquard-bitweave-001."""
import argparse
import json
import math
import re
import sys
from pathlib import Path

TASK = "vle/art-jacquard-bitweave-001"


def unique_object_fields(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise ValueError(f"duplicate JSON object key: {k!r}")
        out[k] = v
    return out


def reject_constant(token):
    raise ValueError(f"non-finite JSON constant not allowed: {token}")


def norm(s):
    if not isinstance(s, str):
        raise ValueError("expected string")
    t = "".join(ch.upper() if ch.isalnum() or ch.isspace() else " " for ch in s)
    return " ".join(t.split())


def write_outputs(rp: Path, rep_path: Path, reward: int, report: dict):
    rp.write_text(f"{int(reward)}\n", encoding="utf-8")
    report["reward"] = float(reward)
    rep_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", required=True, type=Path)
    ap.add_argument("--pred", required=True, type=Path)
    ap.add_argument("--reward", required=True, type=Path)
    ap.add_argument("--report", required=True, type=Path)
    args = ap.parse_args()

    gt = json.loads(args.gt.read_text(encoding="utf-8"))["fields"]
    keys = ["exposition", "city", "year", "feature", "manufacturer", "manufacturer_location"]
    report = {"task": TASK, "valid_format": False, "matched_fields": 0, "reward": 0.0, "error": None}
    reward = 0
    if not args.pred.exists() or not args.pred.is_file():
        report["error"] = "prediction file missing"
        write_outputs(args.reward, args.report, 0, report)
        return 0
    try:
        raw = args.pred.read_text(encoding="utf-8")
        if not raw.strip():
            raise ValueError("empty prediction")
        pred = json.loads(raw, object_pairs_hook=unique_object_fields, parse_constant=reject_constant)
        if not isinstance(pred, dict) or set(pred.keys()) != set(keys):
            raise ValueError(f"top-level keys must be exactly {keys}")
        year = pred["year"]
        if isinstance(year, bool) or not isinstance(year, int) or year != gt["year"]:
            raise ValueError("year must be the exact four-digit integer")
        ok = True
        matched = 0
        for k in keys:
            if k == "year":
                matched += 1
                continue
            if norm(pred[k]) == norm(gt[k]):
                matched += 1
            else:
                ok = False
        report["valid_format"] = True
        report["matched_fields"] = matched
        if ok and matched == len(keys):
            reward = 1
        else:
            report["error"] = "one or more inscription fields do not match"
    except Exception as exc:
        report["error"] = str(exc)[:240]
    report["reward"] = float(reward)
    write_outputs(args.reward, args.report, reward, report)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        print(f"evaluate.py internal error: {exc}", file=sys.stderr)
        sys.exit(2)
