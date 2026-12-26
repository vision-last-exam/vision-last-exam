#!/usr/bin/env python3
"""Deterministic verifier for trans-fpv-heading-001."""
import argparse
import json
import math
import sys
from pathlib import Path


def score_abs_error_deg(abs_err: float) -> float:
    """1.0 if abs_err <= 10 deg, linearly decaying to 0.0 at 35 deg, 0.0 if >= 35 deg."""
    if abs_err <= 10.0:
        return 1.0
    if abs_err >= 35.0:
        return 0.0
    return (35.0 - abs_err) / 25.0


def parse_finite_number(val):
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        return None
    f = float(val)
    if not math.isfinite(f):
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
    gt_map = {str(k): float(v) for k, v in gt_data["heading_changes_deg"].items()}
    ordered_keys = [str(t) for t in gt_data.get("timestamps_sec", sorted(gt_map.keys(), key=float))]

    report = {
        "task": "vle/trans-fpv-heading-001",
        "gt_heading_changes_deg": gt_map,
        "pred_heading_changes_deg": None,
        "valid_format": False,
        "mae_deg": None,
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

        if isinstance(pred_data, dict) and isinstance(pred_data.get("heading_changes_deg"), dict):
            raw_map = {}
            collisions = set()
            for key, value in pred_data["heading_changes_deg"].items():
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
                val = parse_finite_number(raw_map[k])
                if val is None:
                    missing_or_invalid.append(f"invalid number for '{k}': {raw_map[k]!r}")
                else:
                    parsed[k] = val

            report["pred_heading_changes_deg"] = parsed
            if not missing_or_invalid:
                report["valid_format"] = True
                abs_errors = []
                scores = []
                for k in ordered_keys:
                    gt_v = gt_map[k]
                    pred_v = parsed[k]
                    abs_err = abs(pred_v - gt_v)
                    sc = score_abs_error_deg(abs_err)
                    abs_errors.append(abs_err)
                    scores.append(sc)
                    report["per_timestamp"][k] = {
                        "gt_deg": gt_v,
                        "pred_deg": pred_v,
                        "abs_error_deg": round(abs_err, 4),
                        "score": round(sc, 6),
                    }
                report["mae_deg"] = round(sum(abs_errors) / len(abs_errors), 4)
                report["reward"] = round(sum(scores) / len(scores), 6)
            else:
                report["error"] = "; ".join(missing_or_invalid)
        elif report["error"] is None:
            report["error"] = "JSON must be an object containing a 'heading_changes_deg' mapping"

    # VLE_BINARY_PASS_GATE
    report["continuous_score"] = report["reward"]
    _pts = report.get("per_timestamp") or {}
    report["passed"] = bool(report.get("valid_format") and len(_pts) == len(ordered_keys) and all(v["abs_error_deg"] <= 10.0 for v in _pts.values()))
    report["reward"] = 1 if report["passed"] else 0

    args.reward.parent.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.reward.write_text(f"{report['reward']}\n", encoding="utf-8")
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
