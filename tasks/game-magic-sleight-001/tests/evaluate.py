#!/usr/bin/env python3
"""Offline deterministic binary {0, 1} verifier for game-magic-sleight-001."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

VALID_LABELS = frozenset({"transferred", "retained"})


class StrictJSONError(ValueError):
    """Raised on duplicate, whitespace-padded, or colliding keys, or invalid constants."""


def _strict_pairs_hook(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    stripped_seen: set[str] = set()
    for key, val in pairs:
        if not isinstance(key, str):
            raise StrictJSONError("Non-string JSON key")
        if key != key.strip():
            raise StrictJSONError(f"Key has leading/trailing whitespace: {key!r}")
        if key in out or key.strip() in stripped_seen:
            raise StrictJSONError(f"Duplicate or colliding JSON key: {key!r}")
        stripped_seen.add(key.strip())
        out[key] = val
    return out


def _reject_constant(token: str) -> Any:
    raise StrictJSONError(f"Disallowed JSON constant: {token!r}")


def load_strict_json(path: Path) -> Any:
    raw = path.read_bytes().decode("utf-8")
    if not raw.strip():
        raise StrictJSONError("Empty JSON file")
    return json.loads(
        raw,
        object_pairs_hook=_strict_pairs_hook,
        parse_constant=_reject_constant,
    )


def grade(pred_path: Path, gt_path: Path) -> tuple[int, dict[str, Any]]:
    report: dict[str, Any] = {
        "task_id": "game-magic-sleight-001",
        "reward": 0,
        "correct": 0,
        "total": 0,
        "accuracy": 0.0,
        "error": None,
        "per_clip": {},
    }

    try:
        gt_data = json.loads(gt_path.read_text(encoding="utf-8"))
        expected: dict[str, str] = gt_data["answers"]
        expected_keys = set(expected.keys())
        report["total"] = len(expected_keys)
    except Exception as exc:
        report["error"] = f"Failed to load ground truth: {exc}"
        return 0, report

    if not pred_path.is_file():
        report["error"] = f"Answer file not found: {pred_path}"
        return 0, report

    try:
        sub = load_strict_json(pred_path)
    except Exception as exc:
        report["error"] = f"Invalid answer JSON: {exc}"
        return 0, report

    if not isinstance(sub, dict):
        report["error"] = "Top-level JSON value must be an object"
        return 0, report

    if set(sub.keys()) != {"clips"}:
        report["error"] = f"Top-level keys must be exactly {{'clips'}}, got {sorted(sub.keys())}"
        return 0, report

    clips = sub["clips"]
    if not isinstance(clips, dict):
        report["error"] = "'clips' must be a JSON object"
        return 0, report

    sub_keys = set(clips.keys())
    if sub_keys != expected_keys:
        missing = sorted(expected_keys - sub_keys)
        extra = sorted(sub_keys - expected_keys)
        report["error"] = f"Key mismatch: missing={missing}, extra={extra}"
        return 0, report

    correct = 0
    for key in sorted(expected_keys):
        val = clips[key]
        if not isinstance(val, str) or val not in VALID_LABELS:
            report["error"] = (
                f"Invalid label for {key!r}: expected 'transferred' or 'retained', got {val!r}"
            )
            return 0, report
        is_match = val == expected[key]
        if is_match:
            correct += 1
        report["per_clip"][key] = {
            "predicted": val,
            "match": is_match,
        }

    reward = 1 if correct == len(expected_keys) else 0
    report["correct"] = correct
    report["accuracy"] = correct / len(expected_keys) if expected_keys else 0.0
    report["reward"] = reward
    return reward, report


def main() -> int:
    script_dir = Path(__file__).resolve().parent
    default_ws = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
    default_log = Path(os.environ.get("VLE_LOG_DIR", "/logs/verifier"))

    parser = argparse.ArgumentParser(description="Grade game-magic-sleight-001 submission.")
    parser.add_argument("--gt", type=Path, default=script_dir / "gt.json")
    parser.add_argument("--pred", type=Path, default=default_ws / "answer.json")
    parser.add_argument("--reward", type=Path, default=default_log / "reward.txt")
    parser.add_argument("--report", type=Path, default=default_log / "report.json")
    args = parser.parse_args()

    reward, report = grade(args.pred, args.gt)

    args.reward.parent.mkdir(parents=True, exist_ok=True)
    args.reward.write_text(f"{reward}\n", encoding="utf-8")

    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
