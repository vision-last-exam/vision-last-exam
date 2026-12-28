#!/usr/bin/env python3
"""Strict deterministic verifier for phys-thinfilm-code-001."""
import argparse
import json
import math
import sys
from pathlib import Path

TASK = "vle/phys-thinfilm-code-001"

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
    ref = [float(v) for v in gt["thickness_nm"]]
    tol = float(gt["tolerance_nm"])
    report = {"task": TASK, "valid_format": False, "matched": 0, "reward": 0.0, "error": None}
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
        if not isinstance(pred, dict) or set(pred.keys()) != {"thickness_nm"}:
            raise ValueError("top-level keys must be exactly thickness_nm")
        vals = pred["thickness_nm"]
        if not isinstance(vals, list) or len(vals) != len(ref):
            raise ValueError("thickness_nm must be a list of three numbers")
        out = []
        for v in vals:
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
                raise ValueError("thickness_nm entries must be finite numbers")
            out.append(float(v))
        for i, (p, q) in enumerate(zip(out, ref)):
            if abs(p - q) > tol:
                raise ValueError(f"pixel {i+1} thickness differs by more than {tol} nm")
        report["valid_format"] = True
        report["matched"] = len(ref)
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
