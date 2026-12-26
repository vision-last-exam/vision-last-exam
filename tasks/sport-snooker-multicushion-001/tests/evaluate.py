#!/usr/bin/env python3
"""Deterministic verifier for sport-snooker-multicushion-001."""
import argparse
import json
import sys
from pathlib import Path

VALID_OUTCOMES = {
    "top_left",
    "top_right",
    "middle_left",
    "middle_right",
    "bottom_left",
    "bottom_right",
    "miss",
}


def unique_keys(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate JSON key")
    return obj


def normalize_label(raw) -> str:
    if not isinstance(raw, str):
        return ""
    return raw.strip().lower().replace("-", "_").replace(" ", "_")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gt", required=True, type=Path)
    parser.add_argument("--pred", required=True, type=Path)
    parser.add_argument("--reward", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    args = parser.parse_args()

    gt_data = json.loads(args.gt.read_text(encoding="utf-8"))
    gt_outcomes = [normalize_label(x) for x in gt_data["outcomes"]]

    report = {
        "task": "vle/sport-snooker-multicushion-001",
        "gt_outcomes": gt_outcomes,
        "pred_outcomes": None,
        "valid_format": False,
        "exact_matches": 0,
        "total_shots": len(gt_outcomes),
        "pot_vs_miss_accuracy": None,
        "per_shot": [],
        "reward": 0.0,
        "error": None,
    }

    if not args.pred.exists():
        report["error"] = f"prediction file not found: {args.pred}"
    else:
        try:
            pred_data = json.loads(
                args.pred.read_text(encoding="utf-8"), object_pairs_hook=unique_keys
            )
        except Exception as e:
            pred_data = None
            report["error"] = f"invalid JSON: {e}"

        if isinstance(pred_data, dict) and isinstance(pred_data.get("outcomes"), list):
            pred_outcomes = [normalize_label(x) for x in pred_data["outcomes"]]
            report["pred_outcomes"] = pred_outcomes
            if len(pred_outcomes) == len(gt_outcomes) and all(x in VALID_OUTCOMES for x in pred_outcomes):
                report["valid_format"] = True
                exact = 0
                binary_ok = 0
                for idx, (p, g) in enumerate(zip(pred_outcomes, gt_outcomes), start=1):
                    ok = (p == g)
                    bin_match = ((p == "miss") == (g == "miss"))
                    if ok:
                        exact += 1
                    if bin_match:
                        binary_ok += 1
                    report["per_shot"].append({
                        "shot": idx,
                        "gt": g,
                        "pred": p,
                        "correct": ok,
                    })
                report["exact_matches"] = exact
                report["pot_vs_miss_accuracy"] = round(binary_ok / len(gt_outcomes), 6)
                report["reward"] = round(exact / len(gt_outcomes), 6)
            else:
                invalid = [x for x in pred_outcomes if x not in VALID_OUTCOMES]
                report["error"] = (
                    f"expected list of {len(gt_outcomes)} valid outcomes in {sorted(VALID_OUTCOMES)}, "
                    f"got length {len(pred_outcomes)} (invalid: {invalid})"
                )
        elif report["error"] is None:
            report["error"] = "JSON must be an object containing an 'outcomes' list"

    # VLE_BINARY_PASS_GATE
    report["continuous_score"] = report["reward"]
    report["exact_match"] = bool(report.get("valid_format") and report.get("exact_matches") == len(gt_outcomes))
    report["passed"] = report["exact_match"]
    report["reward"] = 1 if report["passed"] else 0

    args.reward.parent.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.reward.write_text(f"{report['reward']}\n", encoding="utf-8")
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
