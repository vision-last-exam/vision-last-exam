#!/usr/bin/env python3
"""Deterministic verifier for trans-rally-speed-002."""
import argparse
import json
import math
import sys
from pathlib import Path


def score_rel_error(rel_err: float) -> float:
    """1.0 if rel_err <= 0.05, linearly decaying to 0.0 at 0.25, 0.0 if >= 0.25."""
    if rel_err <= 0.05:
        return 1.0
    if rel_err >= 0.25:
        return 0.0
    return (0.25 - rel_err) / 0.20


def parse_nonneg_number(val):
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        return None
    f = float(val)
    if not math.isfinite(f) or f < 0.0:
        return None
    return f


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gt", required=True, type=Path)
    parser.add_argument("--pred", required=True, type=Path)
    parser.add_argument("--reward", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    args = parser.parse_args()

    gt_data = json.loads(args.gt.read_text(encoding="utf-8"))
    gt_speeds = {str(k): float(v) for k, v in gt_data["speeds_kmh"].items()}
    ordered_keys = [str(t) for t in gt_data.get("timestamps_sec", sorted(gt_speeds.keys(), key=float))]

    report = {
        "task": "vle/trans-rally-speed-002",
        "gt_speeds_kmh": gt_speeds,
        "pred_speeds_kmh": None,
        "valid_format": False,
        "mae_kmh": None,
        "mean_rel_error": None,
        "per_timestamp": {},
        "reward": 0.0,
        "error": None,
    }

    if not args.pred.exists():
        report["error"] = f"prediction file not found: {args.pred}"
    else:
        try:
            pred_data = json.loads(args.pred.read_text(encoding="utf-8"))
        except Exception as e:
            pred_data = None
            report["error"] = f"invalid JSON: {e}"

        if isinstance(pred_data, dict) and isinstance(pred_data.get("speeds_kmh"), dict):
            raw_map = {}
            collisions = set()
            for key, value in pred_data["speeds_kmh"].items():
                key = key.strip()
                if key in raw_map:
                    collisions.add(key)
                raw_map[key] = value

            parsed = {}
            missing_or_invalid = [
                f"duplicate key after whitespace normalization: {key!r}"
                for key in sorted(collisions)
            ]
            for k in ordered_keys:
                if k in collisions:
                    continue
                if k not in raw_map:
                    missing_or_invalid.append(f"missing key '{k}'")
                    continue
                val = parse_nonneg_number(raw_map[k])
                if val is None:
                    missing_or_invalid.append(f"invalid number for '{k}': {raw_map[k]!r}")
                else:
                    parsed[k] = val

            report["pred_speeds_kmh"] = parsed
            if not missing_or_invalid:
                report["valid_format"] = True
                abs_errors = []
                rel_errors = []
                scores = []
                for k in ordered_keys:
                    gt_v = gt_speeds[k]
                    pred_v = parsed[k]
                    abs_err = abs(pred_v - gt_v)
                    rel_err = abs_err / gt_v
                    sc = score_rel_error(rel_err)
                    abs_errors.append(abs_err)
                    rel_errors.append(rel_err)
                    scores.append(sc)
                    report["per_timestamp"][k] = {
                        "gt_kmh": gt_v,
                        "pred_kmh": pred_v,
                        "abs_error_kmh": round(abs_err, 4),
                        "rel_error": round(rel_err, 6),
                        "score": round(sc, 6),
                    }
                report["mae_kmh"] = round(sum(abs_errors) / len(abs_errors), 4)
                report["mean_rel_error"] = round(sum(rel_errors) / len(rel_errors), 6)
                report["reward"] = round(sum(scores) / len(scores), 6)
            else:
                report["error"] = "; ".join(missing_or_invalid)
        elif report["error"] is None:
            report["error"] = "JSON must be an object containing a 'speeds_kmh' mapping"

    # VLE_BINARY_PASS_GATE
    report["continuous_score"] = report["reward"]
    _pts = report.get("per_timestamp") or {}
    report["passed"] = bool(report.get("valid_format") and len(_pts) == len(ordered_keys) and all(v["rel_error"] <= 0.05 for v in _pts.values()))
    report["reward"] = 1 if report["passed"] else 0

    args.reward.parent.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.reward.write_text(f"{report['reward']}\n", encoding="utf-8")
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
