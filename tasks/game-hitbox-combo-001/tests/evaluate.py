#!/usr/bin/env python3
"""Evaluator for game-hitbox-combo-001."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key!r}")
        result[key] = value
    return result


def write_outputs(reward_path: Path, report_path: Path, reward: int, report: dict) -> None:
    reward_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    reward_path.write_text(f"{reward}\n", encoding="utf-8")
    report_path.write_text(json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gt", required=True)
    parser.add_argument("--pred", required=True)
    parser.add_argument("--reward", required=True)
    parser.add_argument("--report", required=True)
    args = parser.parse_args()

    gt_data = json.loads(Path(args.gt).read_text(encoding="utf-8"))
    gt_matches: dict[str, str] = gt_data["matches"]
    valid_recipes = set(gt_data["valid_recipes"])
    min_correct = int(gt_data.get("min_correct", len(gt_matches)))
    reward_path = Path(args.reward)
    report_path = Path(args.report)
    pred_path = Path(args.pred)

    if not pred_path.exists():
        report = {"status": "missing_prediction", "correct": 0, "total": len(gt_matches), "reward": 0}
        write_outputs(reward_path, report_path, 0, report)
        print(json.dumps(report))
        return 0

    try:
        pred_data = json.loads(pred_path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
    except Exception as exc:
        report = {"status": "invalid_json", "error": str(exc), "correct": 0, "total": len(gt_matches), "reward": 0}
        write_outputs(reward_path, report_path, 0, report)
        print(json.dumps(report))
        return 0

    if not isinstance(pred_data, dict) or not isinstance(pred_data.get("matches"), dict):
        report = {"status": "invalid_schema", "correct": 0, "total": len(gt_matches), "reward": 0}
        write_outputs(reward_path, report_path, 0, report)
        print(json.dumps(report))
        return 0

    pred_matches = pred_data["matches"]
    unexpected_keys = sorted(set(pred_matches) - set(gt_matches))
    per_clip: dict[str, dict] = {}
    invalid_keys: list[str] = []
    seen_vals: set[str] = set()
    duplicate_vals: list[str] = []
    correct = 0

    for cid, gt_rid in sorted(gt_matches.items()):
        raw = pred_matches.get(cid)
        if not isinstance(raw, str):
            invalid_keys.append(cid)
            # Raw invalid values can be arbitrarily nested or overflow to
            # infinity; recording their type keeps diagnostics serializable.
            per_clip[cid] = {"gt": gt_rid, "pred": None, "pred_type": type(raw).__name__, "match": False}
            continue
        norm = raw.strip().upper()
        if norm not in valid_recipes:
            invalid_keys.append(cid)
            per_clip[cid] = {"gt": gt_rid, "pred": norm, "match": False}
            continue
        if norm in seen_vals:
            duplicate_vals.append(norm)
        seen_vals.add(norm)
        is_match = norm == gt_rid
        if is_match:
            correct += 1
        per_clip[cid] = {"gt": gt_rid, "pred": norm, "match": is_match}

    ok = (not unexpected_keys) and (not invalid_keys) and (not duplicate_vals) and (correct >= min_correct)
    reward = 1 if ok else 0
    status = "ok"
    if unexpected_keys:
        status = "invalid_schema"
    elif invalid_keys:
        status = "invalid_values"
    elif duplicate_vals:
        status = "duplicate_recipes"

    report = {
        "status": status,
        "correct": correct,
        "total": len(gt_matches),
        "min_correct": min_correct,
        "invalid_keys": invalid_keys,
        "unexpected_keys": unexpected_keys,
        "duplicate_recipes": sorted(set(duplicate_vals)),
        "reward": reward,
        "per_clip": per_clip,
    }
    write_outputs(reward_path, report_path, reward, report)
    print(f"correct={correct}/{len(gt_matches)} min_correct={min_correct} status={status} reward={reward}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
