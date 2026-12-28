#!/usr/bin/env python3
"""Offline deterministic binary {0, 1} verifier for med-karyotype-gband-001."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

VALID_LABELS = frozenset({str(i) for i in range(1, 23)} | {"X", "Y"})
DENVER_GROUP = {
    **{str(i): "A" for i in range(1, 4)},
    **{str(i): "B" for i in range(4, 6)},
    **{str(i): "C" for i in range(6, 13)},
    **{str(i): "D" for i in range(13, 16)},
    **{str(i): "E" for i in range(16, 19)},
    **{str(i): "F" for i in range(19, 21)},
    **{str(i): "G" for i in range(21, 23)},
    "X": "Sex",
    "Y": "Sex",
}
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
    if not path.exists():
        raise StrictJSONError(f"prediction file not found: {path}")
    if not path.is_file():
        raise StrictJSONError(f"prediction path is not a regular file: {path}")
    size = path.stat().st_size
    if size == 0:
        raise StrictJSONError("prediction file is empty")
    if size > MAX_PRED_BYTES:
        raise StrictJSONError(f"prediction file exceeds {MAX_PRED_BYTES} bytes ({size})")
    try:
        raw = path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError) as exc:
        raise StrictJSONError(f"prediction file could not be read as UTF-8: {exc}") from exc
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
    gt_spreads = gt["spreads"]
    expected_spread_keys = set(gt_spreads.keys())
    total_probes = sum(len(probes) for probes in gt_spreads.values())

    report: dict[str, Any] = {
        "reward": 0,
        "valid": False,
        "total_spreads": len(expected_spread_keys),
        "total_probes": total_probes,
        "correct_probes": 0,
        "denver_group_correct": 0,
        "perfect_spreads": 0,
        "per_spread": {},
        "per_group": {
            g: {"correct": 0, "group_correct": 0, "total": 0}
            for g in ("A", "B", "C", "D", "E", "F", "G", "Sex")
        },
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
    if top_keys != {"spreads"}:
        missing = sorted({"spreads"} - top_keys)
        extra = sorted(top_keys - {"spreads"})
        report["error"] = (
            f"top-level keys must be exactly ['spreads'] (missing={missing}, extra={extra})"
        )
        return 0, report

    pred_spreads = pred["spreads"]
    if not isinstance(pred_spreads, dict):
        report["error"] = f"'spreads' must be an object, got {type(pred_spreads).__name__}"
        return 0, report

    pred_spread_keys = set(pred_spreads.keys())
    if pred_spread_keys != expected_spread_keys:
        missing = sorted(expected_spread_keys - pred_spread_keys)
        extra = sorted(pred_spread_keys - expected_spread_keys)
        report["error"] = f"'spreads' key mismatch (missing={missing}, extra={extra})"
        return 0, report

    for sid in sorted(expected_spread_keys):
        sp_pred = pred_spreads[sid]
        if not isinstance(sp_pred, dict):
            report["error"] = f"spreads[{sid!r}] must be an object, got {type(sp_pred).__name__}"
            return 0, report
        expected_probes = set(gt_spreads[sid].keys())
        actual_probes = set(sp_pred.keys())
        if actual_probes != expected_probes:
            missing = sorted(expected_probes - actual_probes)
            extra = sorted(actual_probes - expected_probes)
            report["error"] = (
                f"spreads[{sid!r}] probe key mismatch (missing={missing}, extra={extra})"
            )
            return 0, report
        for pid in sorted(expected_probes):
            val = sp_pred[pid]
            if not isinstance(val, str):
                report["error"] = (
                    f"spreads[{sid!r}][{pid!r}] must be a string, got {type(val).__name__}"
                )
                return 0, report
            if val not in VALID_LABELS:
                report["error"] = (
                    f"spreads[{sid!r}][{pid!r}] invalid label {val!r}; "
                    f"allowed labels are '1'..'22', 'X', 'Y'"
                )
                return 0, report

    # Schema and label set are strictly valid; compute exact and diagnostic metrics.
    report["valid"] = True
    correct_total = 0
    group_correct_total = 0
    perfect_spreads = 0

    for sid in sorted(expected_spread_keys):
        sp_gt = gt_spreads[sid]
        sp_pred = pred_spreads[sid]
        sp_correct = 0
        sp_group_ok = 0
        sp_total = len(sp_gt)
        for pid in sorted(sp_gt.keys()):
            gt_lbl = sp_gt[pid]
            pr_lbl = sp_pred[pid]
            grp = DENVER_GROUP[gt_lbl]
            report["per_group"][grp]["total"] += 1
            if DENVER_GROUP[pr_lbl] == grp:
                sp_group_ok += 1
                group_correct_total += 1
                report["per_group"][grp]["group_correct"] += 1
            if pr_lbl == gt_lbl:
                sp_correct += 1
                correct_total += 1
                report["per_group"][grp]["correct"] += 1
            else:
                report["mismatches"].append(
                    {
                        "spread": sid,
                        "probe": pid,
                        "expected": gt_lbl,
                        "predicted": pr_lbl,
                        "expected_group": grp,
                        "predicted_group": DENVER_GROUP[pr_lbl],
                    }
                )
        if sp_correct == sp_total:
            perfect_spreads += 1
        report["per_spread"][sid] = {
            "correct": sp_correct,
            "group_correct": sp_group_ok,
            "total": sp_total,
            "exact": sp_correct == sp_total,
        }

    reward = 1 if correct_total == total_probes else 0
    report["reward"] = reward
    report["correct_probes"] = correct_total
    report["denver_group_correct"] = group_correct_total
    report["perfect_spreads"] = perfect_spreads
    report["accuracy"] = round(correct_total / total_probes, 4) if total_probes else 0.0
    report["denver_group_accuracy"] = (
        round(group_correct_total / total_probes, 4) if total_probes else 0.0
    )
    return reward, report


def main() -> int:
    ap = argparse.ArgumentParser(description="Grade med-karyotype-gband-001 predictions.")
    ap.add_argument("--gt", required=True, type=Path)
    ap.add_argument("--pred", required=True, type=Path)
    ap.add_argument("--reward", required=True, type=Path)
    ap.add_argument("--report", required=True, type=Path)
    args = ap.parse_args()

    gt = json.loads(args.gt.read_text(encoding="utf-8"))
    reward, report = evaluate(gt, args.pred)

    args.reward.parent.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.reward.write_text(f"{reward}\n", encoding="utf-8")
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    if report["valid"]:
        print(
            f"evaluated {report['correct_probes']}/{report['total_probes']} exact "
            f"({report['accuracy']*100:.1f}%), "
            f"denver_group={report['denver_group_correct']}/{report['total_probes']} "
            f"({report['denver_group_accuracy']*100:.1f}%), "
            f"perfect_spreads={report['perfect_spreads']}/{report['total_spreads']}, "
            f"reward={reward}"
        )
    else:
        print(f"invalid submission ({report['error']}); reward=0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
