#!/usr/bin/env python3
"""Offline deterministic binary {0, 1} verifier for med-coronary-syntax-001."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

VALID_LABELS = frozenset({"LAD", "DIAG", "LCX", "OM", "RCA_main", "PDA", "PLB"})
MAX_PRED_BYTES = 10 * 1024 * 1024  # 10 MiB safety guard


class StrictJSONError(ValueError):
    """Raised when prediction JSON violates strict uniqueness or standard syntax."""


def _strict_pairs_hook(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    obj: dict[str, Any] = {}
    normalized_seen: dict[str, str] = {}
    for k, v in pairs:
        if k in obj:
            raise StrictJSONError(f"duplicate JSON key: {k!r}")
        k_norm = k.strip()
        if k_norm in normalized_seen:
            raise StrictJSONError(
                f"whitespace-colliding JSON keys: {normalized_seen[k_norm]!r} and {k!r}"
            )
        normalized_seen[k_norm] = k
        obj[k] = v
    return obj


def _reject_non_finite(token: str) -> Any:
    raise StrictJSONError(f"non-standard JSON numeric constant rejected: {token!r}")


def load_strict_json(path: Path) -> Any:
    if not path.is_file():
        raise StrictJSONError(f"prediction file not found: {path}")
    size = path.stat().st_size
    if size == 0:
        raise StrictJSONError("prediction file is empty")
    if size > MAX_PRED_BYTES:
        raise StrictJSONError(f"prediction file exceeds {MAX_PRED_BYTES} bytes ({size})")
    try:
        raw = path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise StrictJSONError(f"prediction file is not valid UTF-8: {exc}") from exc
    if not raw.strip():
        raise StrictJSONError("prediction file contains only whitespace")
    try:
        return json.loads(
            raw,
            object_pairs_hook=_strict_pairs_hook,
            parse_constant=_reject_non_finite,
        )
    except StrictJSONError:
        raise
    except (json.JSONDecodeError, RecursionError, ValueError) as exc:
        raise StrictJSONError(f"invalid JSON: {exc}") from exc


def evaluate(gt: dict[str, Any], pred_path: Path) -> tuple[int, dict[str, Any]]:
    gt_clips = gt["clips"]
    expected_clip_keys = set(gt_clips.keys())
    total_probes = sum(len(probes) for probes in gt_clips.values())

    report: dict[str, Any] = {
        "reward": 0,
        "valid": False,
        "total_clips": len(expected_clip_keys),
        "total_probes": total_probes,
        "correct_probes": 0,
        "perfect_clips": 0,
        "per_clip": {},
        "per_class": {lbl: {"correct": 0, "total": 0} for lbl in sorted(VALID_LABELS)},
        "mismatches": [],
        "error": None,
    }

    try:
        pred = load_strict_json(pred_path)
    except StrictJSONError as exc:
        report["error"] = str(exc)
        return 0, report

    if not isinstance(pred, dict):
        report["error"] = f"top-level JSON must be an object, got {type(pred).__name__}"
        return 0, report

    top_keys = set(pred.keys())
    if top_keys != {"clips"}:
        missing = sorted({"clips"} - top_keys)
        extra = sorted(top_keys - {"clips"})
        report["error"] = f"top-level keys must be exactly ['clips'] (missing={missing}, extra={extra})"
        return 0, report

    pred_clips = pred["clips"]
    if not isinstance(pred_clips, dict):
        report["error"] = f"'clips' must be an object, got {type(pred_clips).__name__}"
        return 0, report

    pred_clip_keys = set(pred_clips.keys())
    if pred_clip_keys != expected_clip_keys:
        missing = sorted(expected_clip_keys - pred_clip_keys)
        extra = sorted(pred_clip_keys - expected_clip_keys)
        report["error"] = f"'clips' key mismatch (missing={missing}, extra={extra})"
        return 0, report

    for cid in sorted(expected_clip_keys):
        clip_pred = pred_clips[cid]
        if not isinstance(clip_pred, dict):
            report["error"] = f"clips[{cid!r}] must be an object, got {type(clip_pred).__name__}"
            return 0, report
        expected_probes = set(gt_clips[cid].keys())
        actual_probes = set(clip_pred.keys())
        if actual_probes != expected_probes:
            missing = sorted(expected_probes - actual_probes)
            extra = sorted(actual_probes - expected_probes)
            report["error"] = f"clips[{cid!r}] probe key mismatch (missing={missing}, extra={extra})"
            return 0, report
        for pid in sorted(expected_probes):
            val = clip_pred[pid]
            if type(val) is not str:
                report["error"] = (
                    f"clips[{cid!r}][{pid!r}] must be a string, got {type(val).__name__}"
                )
                return 0, report
            if val not in VALID_LABELS:
                report["error"] = (
                    f"clips[{cid!r}][{pid!r}] invalid label {val!r}; "
                    f"expected one of {sorted(VALID_LABELS)}"
                )
                return 0, report

    report["valid"] = True
    correct_total = 0
    perfect_clips = 0

    for cid in sorted(expected_clip_keys):
        gt_map = gt_clips[cid]
        pred_map = pred_clips[cid]
        clip_ok = 0
        for pid in sorted(gt_map.keys()):
            exp_lbl = gt_map[pid]
            got_lbl = pred_map[pid]
            report["per_class"][exp_lbl]["total"] += 1
            if got_lbl == exp_lbl:
                clip_ok += 1
                correct_total += 1
                report["per_class"][exp_lbl]["correct"] += 1
            else:
                report["mismatches"].append(
                    {"clip": cid, "probe_id": pid, "predicted": got_lbl, "expected": exp_lbl}
                )
        clip_total = len(gt_map)
        report["per_clip"][cid] = {
            "correct": clip_ok,
            "total": clip_total,
            "passed": clip_ok == clip_total,
        }
        if clip_ok == clip_total:
            perfect_clips += 1

    report["correct_probes"] = correct_total
    report["perfect_clips"] = perfect_clips
    reward = 1 if correct_total == total_probes else 0
    report["reward"] = reward
    return reward, report


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--gt", type=Path, required=True)
    ap.add_argument("--pred", type=Path, required=True)
    ap.add_argument("--reward", type=Path, required=True)
    ap.add_argument("--report", type=Path, required=True)
    args = ap.parse_args()

    gt = json.loads(args.gt.read_text(encoding="utf-8"))
    reward, report = evaluate(gt, args.pred)

    args.reward.parent.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.reward.write_text(f"{reward}\n", encoding="utf-8")
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(
        f"valid={report['valid']} correct={report['correct_probes']}/{report['total_probes']} "
        f"perfect_clips={report['perfect_clips']}/{report['total_clips']} reward={reward}"
    )
    if report["error"]:
        print(f"error={report['error']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
