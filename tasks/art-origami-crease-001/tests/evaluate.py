#!/usr/bin/env python3
"""Deterministic bijective verifier for art-origami-crease-001."""
import argparse
import json
import sys
from pathlib import Path

EXPECTED_CP_KEYS = [str(i) for i in range(1, 9)]
VALID_MODELS = {"A", "B", "C", "D", "E", "F", "G", "H"}


def normalize_model(raw) -> str:
    if not isinstance(raw, str):
        return ""
    s = raw.strip().upper()
    if s.endswith(".PNG"):
        s = s[:-4]
    if s.startswith("MODEL_"):
        s = s[6:].strip()
    elif s.startswith("MODEL "):
        s = s[6:].strip()
    return s


def lookup_cp(raw_matches: dict, cp_key: str):
    candidates = [cp_key, f"cp_{cp_key}", f"CP_{cp_key}", f"cp_{cp_key}.png", f"CP_{cp_key}.png"]
    present = [c for c in candidates if c in raw_matches]
    # An alias is a supported alternative spelling, not an additional answer.
    if len(present) != 1:
        return ""
    return raw_matches[present[0]]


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
    gt_matches = {k: normalize_model(gt_data["matches"][k]) for k in EXPECTED_CP_KEYS}

    report = {
        "task": "vle/art-origami-crease-001",
        "gt_matches": gt_matches,
        "pred_matches": None,
        "valid_format": False,
        "valid_bijection": False,
        "matched_count": 0,
        "total": len(EXPECTED_CP_KEYS),
        "raw_accuracy": 0.0,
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

        if isinstance(pred_data, dict) and isinstance(pred_data.get("matches"), dict):
            raw_matches = pred_data["matches"]
            pred_norm = {k: normalize_model(lookup_cp(raw_matches, k)) for k in EXPECTED_CP_KEYS}
            report["pred_matches"] = pred_norm

            if not all(pred_norm[k] in VALID_MODELS for k in EXPECTED_CP_KEYS):
                report["error"] = (
                    f"all keys {EXPECTED_CP_KEYS} must each have one unambiguous valid model label A..H, got: {pred_norm}"
                )
            else:
                report["valid_format"] = True
                if len(set(pred_norm.values())) != len(VALID_MODELS):
                    report["error"] = (
                        f"matches must form a valid 1-to-1 bijection over A..H (duplicate labels found): {pred_norm}"
                    )
                else:
                    report["valid_bijection"] = True
                    matched = sum(1 for k in EXPECTED_CP_KEYS if pred_norm[k] == gt_matches[k])
                    # Chance-adjusted bijective reward: expected matches for random bijection is 1.0
                    reward = round(max(0.0, (matched - 1) / (len(EXPECTED_CP_KEYS) - 1)), 6)
                    report["matched_count"] = matched
                    report["raw_accuracy"] = round(matched / len(EXPECTED_CP_KEYS), 6)
                    report["exact_match"] = (matched == len(EXPECTED_CP_KEYS))
                    report["reward"] = reward
        elif report["error"] is None:
            report["error"] = "JSON must be an object containing a 'matches' object"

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
