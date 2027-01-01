#!/usr/bin/env python3
"""Deterministic Harbor 1.4 evaluator for forensics-chat-mosaic-multi-001."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

MAP = "answers"


def norm(text: str) -> str:
    """Exact match: only leading/trailing whitespace is ignored."""
    return text.strip()


def unique_object_fields(pairs):
    # Reject conflicting or redundant literal keys before JSON decoding drops them.
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON object key: {key!r}")
        result[key] = value
    return result


def reject_constant(value):
    raise ValueError(f"non-standard JSON numeric constant: {value}")


def aliases(key: str) -> list[str]:
    # `chat_01.jpg` is accepted as an alternative spelling of `chat_01`, never as an extra answer.
    return [key, f"{key}.jpg"]


def is_valid_text(value) -> bool:
    if not isinstance(value, str):
        return False
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:  # lone surrogates
        return False
    return True


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gt", required=True, type=Path)
    parser.add_argument("--pred", required=True, type=Path)
    parser.add_argument("--reward", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    args = parser.parse_args()

    gt = json.loads(args.gt.read_text(encoding="utf-8"))
    gt_map: dict[str, str] = gt[MAP]
    min_correct = int(gt.get("min_correct", len(gt_map)))

    report = {
        "task": "vle/forensics-chat-mosaic-multi-001",
        "valid_format": False,
        "correct": 0,
        "total": len(gt_map),
        "min_correct": min_correct,
        "per_image": None,
        "passed": False,
        "reward": 0,
        "error": None,
    }

    pred_data = None
    if not args.pred.exists():
        report["error"] = f"prediction file not found: {args.pred}"
    else:
        try:
            pred_data = json.loads(args.pred.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object_fields, parse_constant=reject_constant)
        except Exception as exc:
            report["error"] = f"invalid JSON: {exc}"

    if pred_data is not None:
        raw = pred_data.get(MAP) if isinstance(pred_data, dict) else None
        if isinstance(pred_data, dict) and set(pred_data) != {MAP}:
            report["error"] = f"top-level object must contain only {MAP!r}"
        elif not isinstance(raw, dict):
            report["error"] = f"JSON must be an object containing an '{MAP}' object"
        else:
            allowed = {a for k in gt_map for a in aliases(k)}
            unknown = sorted(k for k in raw if k not in allowed)
            pred_map: dict[str, str] = {}
            problems: list[str] = []
            for k in gt_map:
                present = [a for a in aliases(k) if a in raw]
                if len(present) != 1:
                    problems.append(f"{k}: expected exactly one of {aliases(k)}, found {present}")
                elif not is_valid_text(raw[present[0]]):
                    problems.append(f"{k}: value must be a valid UTF-8 string")
                else:
                    pred_map[k] = raw[present[0]]
            if unknown:
                problems.append(f"unknown keys: {unknown}")
            if problems:
                report["error"] = "; ".join(problems)
            else:
                report["valid_format"] = True
                per_image = {k: norm(pred_map[k]) == norm(v) for k, v in gt_map.items()}
                correct = sum(per_image.values())
                report["per_image"] = per_image
                report["correct"] = correct
                report["passed"] = correct >= min_correct

    report["reward"] = 1 if report["passed"] else 0
    args.reward.parent.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.reward.write_text(f"{report['reward']}\n", encoding="utf-8")
    args.report.write_text(json.dumps(report, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
    print(f"correct={report['correct']}/{report['total']} (min={min_correct}) -> reward={report['reward']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
