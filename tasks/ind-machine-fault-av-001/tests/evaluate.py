#!/usr/bin/env python3
"""Deterministic verifier for ind-machine-fault-av-001."""
import argparse
import json
import sys
from pathlib import Path

VALID_STATES = {
    "normal",
    "rod_knock",
    "valvetrain_rocker_lifter",
    "belt_tensioner",
    "timing_vtc_rattle",
    "idler_pulley_bearing",
    "ac_compressor_clutch",
    "ignition_misfire",
}


def norm_state(val):
    if not isinstance(val, str):
        return None
    s = val.strip().lower().replace("-", "_").replace(" ", "_")
    return s if s in VALID_STATES else None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gt", required=True, type=Path)
    parser.add_argument("--pred", required=True, type=Path)
    parser.add_argument("--reward", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    args = parser.parse_args()

    gt_data = json.loads(args.gt.read_text(encoding="utf-8"))
    gt_diag = {str(k): norm_state(v) for k, v in gt_data["diagnoses"].items()}
    ordered_keys = sorted(gt_diag.keys(), key=int)

    report = {
        "task": "vle/ind-machine-fault-av-001",
        "gt_diagnoses": gt_diag,
        "pred_diagnoses": None,
        "valid_format": False,
        "correct_count": 0,
        "total_clips": len(ordered_keys),
        "min_correct_required": 10,
        "per_clip": {},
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

        if isinstance(pred_data, dict) and isinstance(pred_data.get("diagnoses"), dict):
            raw_map = {}
            collisions = set()
            for key, value in pred_data["diagnoses"].items():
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
                val = norm_state(raw_map[k])
                if val is None:
                    missing_or_invalid.append(f"invalid state for '{k}': {raw_map[k]!r}")
                else:
                    parsed[k] = val

            report["pred_diagnoses"] = parsed
            if not missing_or_invalid:
                report["valid_format"] = True
                correct = 0
                for k in ordered_keys:
                    ok = (parsed[k] == gt_diag[k])
                    if ok:
                        correct += 1
                    report["per_clip"][k] = {"gt": gt_diag[k], "pred": parsed[k], "correct": ok}
                report["correct_count"] = correct
                report["continuous_score"] = round(correct / len(ordered_keys), 6)
                report["passed"] = (correct == len(ordered_keys))
                report["reward"] = 1 if report["passed"] else 0
            else:
                report["error"] = "; ".join(missing_or_invalid)
        elif report["error"] is None:
            report["error"] = "JSON must be an object containing a 'diagnoses' mapping"

    args.reward.parent.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.reward.write_text(f"{report['reward']}\n", encoding="utf-8")
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
