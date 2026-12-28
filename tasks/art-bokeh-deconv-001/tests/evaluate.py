#!/usr/bin/env python3
"""Strict deterministic verifier for art-bokeh-deconv-001."""
import argparse
import json
import math
import sys
from pathlib import Path

TASK = "vle/art-bokeh-deconv-001"

def unique_object_fields(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise ValueError(f"duplicate JSON object key: {k!r}")
        out[k] = v
    return out

def reject_constant(token):
    raise ValueError(f"non-finite JSON constant not allowed: {token}")

def write_outputs(rp: Path, rep: Path, reward: int, report: dict):
    rp.write_text(f"{int(reward)}\n", encoding="utf-8")
    report["reward"] = float(reward)
    rep.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", required=True, type=Path)
    ap.add_argument("--pred", required=True, type=Path)
    ap.add_argument("--reward", required=True, type=Path)
    ap.add_argument("--report", required=True, type=Path)
    args = ap.parse_args()
    gt = json.loads(args.gt.read_text(encoding="utf-8"))
    ref = float(gt["repeat_dx"])
    tol = float(gt["tolerance_px"])
    report = {"task": TASK, "valid_format": False, "reward": 0.0, "error": None}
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
        if not isinstance(pred, dict) or set(pred.keys()) != {"repeat_dx"}:
            raise ValueError("top-level keys must be exactly repeat_dx")
        v = pred["repeat_dx"]
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
            raise ValueError("repeat_dx must be a finite number")
        if abs(float(v) - ref) > tol:
            raise ValueError(f"repeat_dx differs from GT by more than {tol} px")
        report["valid_format"] = True
        report["reward"] = 1.0
        reward = 1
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
