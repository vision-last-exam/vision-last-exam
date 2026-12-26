#!/usr/bin/env python3
"""Deterministic verifier for bio-bioscan-cryptic-001."""
import argparse
import json
import sys
from pathlib import Path

VALID_GROUPS = {"A", "B", "C"}


def normalize_group(raw) -> str:
    if not isinstance(raw, str):
        return ""
    s = raw.strip().upper()
    if s.startswith("GROUP "):
        s = s[6:].strip()
    if s.startswith("GROUP_"):
        s = s[6:].strip()
    return s


def unique_object_fields(pairs):
    # Reject conflicting or redundant literal keys before JSON decoding drops them.
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON object key: {key!r}")
        result[key] = value
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gt", required=True, type=Path)
    parser.add_argument("--pred", required=True, type=Path)
    parser.add_argument("--reward", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    args = parser.parse_args()

    gt_data = json.loads(args.gt.read_text(encoding="utf-8"))
    gt_preds = {k: normalize_group(v) for k, v in gt_data["predictions"].items()}
    expected_keys = sorted(gt_preds.keys())

    report = {
        "task": "vle/bio-bioscan-cryptic-001",
        "gt_predictions": gt_preds,
        "pred_predictions": None,
        "valid_format": False,
        "correct_count": 0,
        "total": len(expected_keys),
        "exact_match": False,
        "reward": 0.0,
        "error": None,
    }

    if not args.pred.exists():
        report["error"] = f"prediction file not found: {args.pred}"
    else:
        try:
            pred_data = json.loads(args.pred.read_text(encoding="utf-8"), object_pairs_hook=unique_object_fields)
        except Exception as e:
            pred_data = None
            report["error"] = f"invalid JSON: {e}"

        if isinstance(pred_data, dict) and isinstance(pred_data.get("predictions"), dict):
            raw_preds = pred_data["predictions"]
            pred_norm = {}
            for k in expected_keys:
                present = [c for c in (k, f"{k}.jpg") if c in raw_preds]
                # A filename alias may replace, but not accompany, the query ID.
                pred_norm[k] = normalize_group(raw_preds[present[0]]) if len(present) == 1 else ""
            report["pred_predictions"] = pred_norm
            if all(pred_norm[k] in VALID_GROUPS for k in expected_keys):
                report["valid_format"] = True
                correct = sum(1 for k in expected_keys if pred_norm[k] == gt_preds[k])
                reward = round(correct / len(expected_keys), 6)
                report["correct_count"] = correct
                report["exact_match"] = (correct == len(expected_keys))
                report["reward"] = reward
            else:
                report["error"] = (
                    f"all keys {expected_keys} must each have one unambiguous valid group label A, B, or C, got: {pred_norm}"
                )
        elif report["error"] is None:
            report["error"] = "JSON must be an object containing a 'predictions' object"

    # VLE_BINARY_PASS_GATE
    report["continuous_score"] = report["reward"]
    report["passed"] = bool(report.get("valid_format") and report.get("exact_match"))
    report["reward"] = 1 if report["passed"] else 0

    args.reward.parent.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.reward.write_text(f"{report['reward']}\n", encoding="utf-8")
    args.report.write_text(json.dumps(report, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
