#!/usr/bin/env python3
"""Deterministic verifier for phys-windtunnel-wake-001."""
import argparse
import json
import sys
from pathlib import Path


def normalize_key(raw) -> str:
    s = str(raw).strip().lower()
    if s.startswith("case"):
        s = s[4:].strip()
    return s


def normalize_label(raw) -> str:
    if not isinstance(raw, str):
        return ""
    return raw.strip().lower().replace("-", "_").replace(" ", "_")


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
    gt_cases = {normalize_key(k): normalize_label(v) for k, v in gt_data["cases"].items()}
    valid_labels = {normalize_label(x) for x in gt_data["valid_labels"]}
    expected_keys = sorted(gt_cases.keys(), key=lambda x: int(x))

    report = {
        "task": "vle/phys-windtunnel-wake-001",
        "gt_cases": gt_cases,
        "pred_cases": None,
        "valid_format": False,
        "matched_cases": 0,
        "total_cases": len(expected_keys),
        "per_case_correct": {},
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

        if isinstance(pred_data, dict) and isinstance(pred_data.get("cases"), dict):
            raw_cases = pred_data["cases"]
            pred_cases = {}
            duplicates = set()
            for raw_key, value in raw_cases.items():
                key = normalize_key(raw_key)
                if key in pred_cases:
                    duplicates.add(key)
                else:
                    pred_cases[key] = normalize_label(value)
            report["pred_cases"] = pred_cases

            missing = [k for k in expected_keys if k not in pred_cases]
            invalid = {k: pred_cases[k] for k in expected_keys if k in pred_cases and pred_cases[k] not in valid_labels}
            if duplicates:
                report["error"] = f"duplicate normalized case keys: {sorted(duplicates)}"
            elif missing:
                report["error"] = f"missing case keys: {missing}"
            elif invalid:
                report["error"] = f"invalid labels: {invalid}; valid labels are {sorted(valid_labels)}"
            else:
                report["valid_format"] = True
                per_case = {k: (pred_cases[k] == gt_cases[k]) for k in expected_keys}
                matched = sum(1 for ok in per_case.values() if ok)
                report["per_case_correct"] = per_case
                report["matched_cases"] = matched
                report["exact_match"] = (matched == len(expected_keys))
                report["reward"] = round(matched / len(expected_keys), 6)
        elif report["error"] is None:
            report["error"] = "JSON must be an object containing a 'cases' mapping for keys '1'..'6'"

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
