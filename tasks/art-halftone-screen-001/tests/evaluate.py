#!/usr/bin/env python3
"""Strict deterministic verifier for art-halftone-screen-001.

Reward is 1 iff /workspace/answer.json is a JSON object with exactly the keys
"frequency_cycles_per_1000px" and "angle_deg", both finite real numbers, within
±2.5 cycles/1000px and ±0.5 degrees (modulo 90) of ground truth.
Malformed input exits 0 with reward 0.
"""
import argparse
import json
import math
import sys
from pathlib import Path

TASK = "vle/art-halftone-screen-001"


def unique_object_fields(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError(f"duplicate JSON object key: {key!r}")
        out[key] = value
    return out


def reject_constant(token):
    raise ValueError(f"non-finite JSON constant not allowed: {token}")


def as_finite_number(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a JSON number")
    if not math.isfinite(float(value)):
        raise ValueError(f"{name} must be finite")
    return float(value)


def write_outputs(reward_path: Path, report_path: Path, reward: int, report: dict) -> None:
    reward_path.write_text(f"{int(reward)}\n", encoding="utf-8")
    report["reward"] = float(reward)
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", required=True, type=Path)
    ap.add_argument("--pred", required=True, type=Path)
    ap.add_argument("--reward", required=True, type=Path)
    ap.add_argument("--report", required=True, type=Path)
    args = ap.parse_args()

    gt = json.loads(args.gt.read_text(encoding="utf-8"))
    exp_freq = float(gt["expected_frequency_cycles_per_1000px"])
    exp_ang = float(gt["expected_angle_deg"]) % 90.0
    freq_tol = float(gt["frequency_tolerance"])
    ang_tol = float(gt["angle_tolerance_deg"])

    report = {
        "task": TASK,
        "valid_format": False,
        "predicted": None,
        "expected_frequency": exp_freq,
        "expected_angle_mod90": exp_ang,
        "frequency_tolerance": freq_tol,
        "angle_tolerance_deg": ang_tol,
        "reward": 0.0,
        "error": None,
    }
    reward = 0

    if not args.pred.exists() or not args.pred.is_file():
        report["error"] = f"prediction file not found or not a file: {args.pred}"
        write_outputs(args.reward, args.report, 0, report)
        return 0

    try:
        text = args.pred.read_text(encoding="utf-8")
    except Exception as exc:
        report["error"] = f"cannot read UTF-8 prediction: {exc}"
        write_outputs(args.reward, args.report, 0, report)
        return 0

    if not text.strip():
        report["error"] = "empty prediction file"
        write_outputs(args.reward, args.report, 0, report)
        return 0

    try:
        pred = json.loads(text, object_pairs_hook=unique_object_fields, parse_constant=reject_constant)
    except Exception as exc:
        report["error"] = f"invalid JSON: {exc}"
        write_outputs(args.reward, args.report, 0, report)
        return 0

    if not isinstance(pred, dict):
        report["error"] = "top-level JSON value must be an object"
        write_outputs(args.reward, args.report, 0, report)
        return 0
    if set(pred.keys()) != {"frequency_cycles_per_1000px", "angle_deg"}:
        report["error"] = f"top-level keys must be exactly ['angle_deg', 'frequency_cycles_per_1000px']; got {sorted(pred.keys())}"
        write_outputs(args.reward, args.report, 0, report)
        return 0

    try:
        pf = as_finite_number(pred["frequency_cycles_per_1000px"], "frequency_cycles_per_1000px")
        pa = as_finite_number(pred["angle_deg"], "angle_deg")
    except Exception as exc:
        report["error"] = str(exc)
        write_outputs(args.reward, args.report, 0, report)
        return 0

    if pf <= 0:
        report["error"] = "frequency_cycles_per_1000px must be positive"
        write_outputs(args.reward, args.report, 0, report)
        return 0

    pred_mod = pa % 90.0
    diff_freq = abs(pf - exp_freq)
    raw_ang_diff = abs(pred_mod - exp_ang)
    diff_ang = min(raw_ang_diff, 90.0 - raw_ang_diff)
    ok = (diff_freq <= freq_tol) and (diff_ang <= ang_tol)

    report["valid_format"] = True
    report["predicted"] = {
        "frequency_cycles_per_1000px": pf,
        "angle_deg": pa,
        "angle_mod90": pred_mod,
    }
    report["abs_frequency_error"] = diff_freq
    report["circular_angle_error_mod90_deg"] = diff_ang
    report["reward"] = 1.0 if ok else 0.0
    if not ok:
        report["error"] = "predicted screen parameters outside tolerance"
    write_outputs(args.reward, args.report, 1 if ok else 0, report)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        print(f"evaluate.py internal error: {exc}", file=sys.stderr)
        sys.exit(2)
