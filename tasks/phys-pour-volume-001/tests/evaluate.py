#!/usr/bin/env python3
"""Deterministic verifier for phys-pour-volume-001."""
import argparse
import json
import math
import sys
from pathlib import Path


def score_rel_error(rel_err: float, full_thresh: float = 0.10, zero_thresh: float = 0.35) -> float:
    """1.0 if rel_err <= full_thresh, linearly decaying to 0.0 at zero_thresh, 0.0 if >= zero_thresh."""
    if rel_err <= full_thresh:
        return 1.0
    if rel_err >= zero_thresh:
        return 0.0
    return (zero_thresh - rel_err) / (zero_thresh - full_thresh)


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
    gt_pours = {str(k): float(v) for k, v in gt_data["pours_g"].items()}
    ordered_keys = [str(k) for k in gt_data.get("pour_keys", sorted(gt_pours.keys(), key=int))]
    scoring = gt_data.get("scoring", {})
    max_rel_thresh = float(scoring.get("max_rel_error_threshold", 0.15))
    mean_rel_thresh = float(scoring.get("mean_rel_error_threshold", 0.10))
    full_thresh = float(scoring.get("rel_err_full_score", 0.10))
    zero_thresh = float(scoring.get("rel_err_zero_score", 0.35))

    report = {
        "task": "vle/phys-pour-volume-001",
        "gt_pours_g": gt_pours,
        "pred_pours_g": None,
        "valid_format": False,
        "mae_g": None,
        "mean_rel_error": None,
        "max_rel_error": None,
        "per_pour": {},
        "pass_thresholds": {
            "mean_rel_error_lte": mean_rel_thresh,
            "max_rel_error_lte": max_rel_thresh,
        },
        "continuous_score": 0.0,
        "passed": False,
        "reward": 0,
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

        if isinstance(pred_data, dict) and isinstance(pred_data.get("pours_g"), dict):
            raw_map = {}
            collisions = set()
            for key, value in pred_data["pours_g"].items():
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
            extra_keys = sorted(set(raw_map.keys()) - set(ordered_keys))
            if extra_keys:
                missing_or_invalid.append(f"unexpected keys: {extra_keys}")

            report["pred_pours_g"] = parsed
            if not missing_or_invalid:
                report["valid_format"] = True
                abs_errors = []
                rel_errors = []
                scores = []
                for k in ordered_keys:
                    gt_v = gt_pours[k]
                    pred_v = parsed[k]
                    abs_err = abs(pred_v - gt_v)
                    rel_err = abs_err / gt_v
                    sc = score_rel_error(rel_err, full_thresh=full_thresh, zero_thresh=zero_thresh)
                    abs_errors.append(abs_err)
                    rel_errors.append(rel_err)
                    scores.append(sc)
                    report["per_pour"][k] = {
                        "gt_g": gt_v,
                        "pred_g": pred_v,
                        "abs_error_g": round(abs_err, 4),
                        "rel_error": round(rel_err, 6),
                        "score": round(sc, 6),
                    }
                mean_rel = sum(rel_errors) / len(rel_errors)
                max_rel = max(rel_errors)
                cont_score = sum(scores) / len(scores)
                passed = (mean_rel <= mean_rel_thresh) and (max_rel <= max_rel_thresh)

                report["mae_g"] = round(sum(abs_errors) / len(abs_errors), 4)
                report["mean_rel_error"] = round(mean_rel, 6)
                report["max_rel_error"] = round(max_rel, 6)
                report["continuous_score"] = round(cont_score, 6)
                report["passed"] = bool(passed)
                report["reward"] = 1 if passed else 0
            else:
                report["error"] = "; ".join(missing_or_invalid)
        elif report["error"] is None:
            report["error"] = "JSON must be an object containing a 'pours_g' mapping with keys '1'..'6'"

    args.reward.parent.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.reward.write_text(f"{report['reward']}\n", encoding="utf-8")
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
