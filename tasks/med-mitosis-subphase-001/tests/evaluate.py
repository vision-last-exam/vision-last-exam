#!/usr/bin/env python3
"""Strict binary verifier for med-mitosis-subphase-001.

Writes strict binary reward {0, 1} to reward.txt and structured diagnostics
to report.json. Never crashes on malformed/adversarial submissions.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter
from typing import Any

MAX_PRED_BYTES = 1 * 1024 * 1024  # 1 MiB cap against adversarial payloads


def _reject_constant(token: str) -> None:
    raise ValueError(f"Non-standard JSON constant not allowed: {token}")


def _strict_object_pairs_hook(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    seen_stripped: dict[str, str] = {}
    for key, val in pairs:
        if key in out:
            raise ValueError(f"Duplicate JSON key detected: {key!r}")
        stripped = key.strip()
        if stripped in seen_stripped:
            raise ValueError(
                f"Whitespace-colliding JSON keys detected: {seen_stripped[stripped]!r} vs {key!r}"
            )
        seen_stripped[stripped] = key
        out[key] = val
    return out


def _write_outputs(reward_path: str, report_path: str, reward: int, report: dict[str, Any]) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(reward_path)), exist_ok=True)
    os.makedirs(os.path.dirname(os.path.abspath(report_path)), exist_ok=True)
    with open(reward_path, "w", encoding="utf-8") as f:
        f.write(f"{1 if reward == 1 else 0}\n")
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, sort_keys=False)
        f.write("\n")


def evaluate(gt_path: str, pred_path: str) -> tuple[int, dict[str, Any]]:
    with open(gt_path, "r", encoding="utf-8") as f:
        gt_data = json.load(f)

    valid_classes: list[str] = list(gt_data["valid_classes"])
    valid_set = set(valid_classes)
    gt_answers: dict[str, str] = dict(gt_data["answers"])
    plates_map: dict[str, list[str]] = dict(gt_data.get("plates", {}))
    expected_keys = set(gt_answers.keys())
    total_queries = len(expected_keys)

    base_report: dict[str, Any] = {
        "task_id": gt_data.get("task_id", "med-mitosis-subphase-001"),
        "reward": 0,
        "valid_submission": False,
        "error": None,
        "total_queries": total_queries,
        "correct_queries": 0,
        "accuracy": 0.0,
        "exact_plates": 0,
        "total_plates": len(plates_map),
        "per_class": {},
        "confusion_matrix": {},
        "errors": [],
    }

    if not os.path.exists(pred_path):
        base_report["error"] = f"Prediction file not found: {pred_path}"
        return 0, base_report

    if not os.path.isfile(pred_path):
        base_report["error"] = f"Prediction path is not a regular file: {pred_path}"
        return 0, base_report

    try:
        file_size = os.path.getsize(pred_path)
    except OSError as exc:
        base_report["error"] = f"Failed to stat prediction file: {exc}"
        return 0, base_report

    if file_size == 0:
        base_report["error"] = "Prediction file is empty"
        return 0, base_report

    if file_size > MAX_PRED_BYTES:
        base_report["error"] = f"Prediction file exceeds size limit ({file_size} > {MAX_PRED_BYTES} bytes)"
        return 0, base_report

    try:
        with open(pred_path, "rb") as f:
            raw_bytes = f.read()
        raw_text = raw_bytes.decode("utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        base_report["error"] = f"Failed to read UTF-8 prediction file: {exc}"
        return 0, base_report

    try:
        pred_obj = json.loads(
            raw_text,
            object_pairs_hook=_strict_object_pairs_hook,
            parse_constant=_reject_constant,
        )
    except (json.JSONDecodeError, ValueError, RecursionError) as exc:
        base_report["error"] = f"Invalid JSON: {exc}"
        return 0, base_report

    if not isinstance(pred_obj, dict):
        base_report["error"] = f"Top-level JSON must be an object, got {type(pred_obj).__name__}"
        return 0, base_report

    pred_keys = set(pred_obj.keys())
    missing_keys = sorted(expected_keys - pred_keys)
    extra_keys = sorted(pred_keys - expected_keys)
    if missing_keys or extra_keys:
        parts = []
        if missing_keys:
            parts.append(f"missing {len(missing_keys)} key(s): {missing_keys[:5]}")
        if extra_keys:
            parts.append(f"extra {len(extra_keys)} key(s): {extra_keys[:5]}")
        base_report["error"] = "Key mismatch: " + "; ".join(parts)
        return 0, base_report

    # Validate value types & exact canonical tokens
    invalid_values = []
    for qid in sorted(expected_keys):
        val = pred_obj[qid]
        if type(val) is not str:
            invalid_values.append(f"{qid}: expected str, got {type(val).__name__}")
        elif val not in valid_set:
            invalid_values.append(f"{qid}: invalid class {val!r}")
    if invalid_values:
        base_report["error"] = "Invalid class values: " + "; ".join(invalid_values[:5])
        return 0, base_report

    # Schema is valid; grade all queried targets strictly
    base_report["valid_submission"] = True
    correct = 0
    per_class_total: Counter[str] = Counter()
    per_class_correct: Counter[str] = Counter()
    cm: dict[str, dict[str, int]] = {t: {p: 0 for p in valid_classes} for t in valid_classes}
    mismatches = []

    for qid in sorted(expected_keys):
        true_lbl = gt_answers[qid]
        pred_lbl = pred_obj[qid]
        per_class_total[true_lbl] += 1
        cm[true_lbl][pred_lbl] += 1
        if pred_lbl == true_lbl:
            correct += 1
            per_class_correct[true_lbl] += 1
        else:
            mismatches.append({"query_id": qid, "gt": true_lbl, "pred": pred_lbl})

    exact_plates = 0
    for pid, qids in sorted(plates_map.items()):
        if qids and all(pred_obj[q] == gt_answers[q] for q in qids):
            exact_plates += 1

    reward = 1 if correct == total_queries else 0
    base_report["reward"] = reward
    base_report["correct_queries"] = correct
    base_report["accuracy"] = round(correct / total_queries, 6) if total_queries else 0.0
    base_report["exact_plates"] = exact_plates
    base_report["per_class"] = {
        cls: {
            "correct": per_class_correct[cls],
            "total": per_class_total[cls],
            "accuracy": round(per_class_correct[cls] / per_class_total[cls], 6)
            if per_class_total[cls]
            else 0.0,
        }
        for cls in valid_classes
    }
    base_report["confusion_matrix"] = cm
    base_report["errors"] = mismatches
    return reward, base_report


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate med-mitosis-subphase-001 predictions.")
    parser.add_argument("--gt", required=True, help="Path to tests/gt.json")
    parser.add_argument("--pred", required=True, help="Path to /workspace/answer.json")
    parser.add_argument("--reward", required=True, help="Output path for reward.txt")
    parser.add_argument("--report", required=True, help="Output path for report.json")
    args = parser.parse_args()

    try:
        reward, report = evaluate(args.gt, args.pred)
    except Exception as exc:  # pragma: no cover - defensive catch-all
        reward = 0
        report = {
            "task_id": "med-mitosis-subphase-001",
            "reward": 0,
            "valid_submission": False,
            "error": f"Unexpected evaluator error: {exc}",
        }

    _write_outputs(args.reward, args.report, reward, report)
    if report.get("error"):
        print(f"FAIL (reward=0): {report['error']}")
    else:
        print(
            f"{'PASS' if reward == 1 else 'FAIL'} (reward={reward}): "
            f"{report['correct_queries']}/{report['total_queries']} queries "
            f"({report['accuracy']*100:.1f}%), exact_plates={report['exact_plates']}/{report['total_plates']}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
