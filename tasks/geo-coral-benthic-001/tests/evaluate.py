#!/usr/bin/env python3
"""Offline deterministic exact-match verifier for geo-coral-benthic-001."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

MAX_BYTES = 65536
CLASSES = ("CCA", "CORAL", "MA", "TURF")


def write_result(log_dir: Path, reward: int, report: dict[str, Any]) -> None:
    log_dir.mkdir(parents=True, exist_ok=True)
    (log_dir / "reward.txt").write_text(f"{reward}\n", encoding="utf-8")
    (log_dir / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


def parse_json_no_duplicates(text: str) -> Any:
    def hook(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        out: dict[str, Any] = {}
        for k, v in pairs:
            if k in out:
                raise ValueError(f"duplicate JSON key: {k!r}")
            out[k] = v
        return out

    return json.loads(text, object_pairs_hook=hook)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", required=True)
    parser.add_argument("--gt", required=True)
    parser.add_argument("--log-dir", required=True)
    args = parser.parse_args()

    workspace = Path(args.workspace)
    log_dir = Path(args.log_dir)
    gt_labels: dict[str, str] = json.loads(Path(args.gt).read_text(encoding="utf-8"))["labels"]

    ans_path = workspace / "answer.json"
    if not ans_path.exists():
        write_result(log_dir, 0, {"status": "missing_answer", "reward": 0})
        return 0
    if ans_path.is_symlink() or not ans_path.is_file():
        write_result(log_dir, 0, {"status": "invalid_answer_file_type", "reward": 0})
        return 0
    try:
        file_size = ans_path.stat().st_size
    except OSError as exc:
        write_result(log_dir, 0, {"status": "stat_error", "error": str(exc), "reward": 0})
        return 0
    if file_size > MAX_BYTES:
        write_result(log_dir, 0, {"status": "answer_too_large", "bytes": file_size, "reward": 0})
        return 0

    try:
        raw = ans_path.read_bytes()
    except OSError as exc:
        write_result(log_dir, 0, {"status": "read_error", "error": str(exc), "reward": 0})
        return 0
    if len(raw) > MAX_BYTES:
        write_result(log_dir, 0, {"status": "answer_too_large", "bytes": len(raw), "reward": 0})
        return 0

    try:
        payload = parse_json_no_duplicates(raw.decode("utf-8"))
    except Exception as exc:
        write_result(log_dir, 0, {"status": "invalid_json", "error": str(exc), "reward": 0})
        return 0

    if not isinstance(payload, dict) or set(payload.keys()) != {"labels"}:
        write_result(
            log_dir,
            0,
            {"status": "schema_error", "error": "top-level object must contain only key 'labels'", "reward": 0},
        )
        return 0

    pred_labels = payload["labels"]
    expected_ids = set(gt_labels.keys())
    if not isinstance(pred_labels, dict) or set(pred_labels.keys()) != expected_ids:
        write_result(
            log_dir,
            0,
            {"status": "schema_error", "error": f"labels keys must match all {len(expected_ids)} manifest probe_ids exactly", "reward": 0},
        )
        return 0

    valid_set = set(CLASSES)
    correct = 0
    tp = {c: 0 for c in CLASSES}
    fp = {c: 0 for c in CLASSES}
    fn = {c: 0 for c in CLASSES}
    mismatches: dict[str, dict[str, str]] = {}

    for pid in sorted(expected_ids):
        pv = pred_labels[pid]
        if not isinstance(pv, str) or pv not in valid_set:
            write_result(
                log_dir,
                0,
                {"status": "schema_error", "probe_id": pid, "error": f"invalid class label {repr(pv)[:80]}", "reward": 0},
            )
            return 0
        gv = gt_labels[pid]
        if pv == gv:
            correct += 1
            tp[gv] += 1
        else:
            fp[pv] += 1
            fn[gv] += 1
            mismatches[pid] = {"pred": pv, "gt": gv}

    total = len(expected_ids)
    acc = correct / total
    per_class_f1: dict[str, float] = {}
    for c in CLASSES:
        denom = 2 * tp[c] + fp[c] + fn[c]
        per_class_f1[c] = (2.0 * tp[c] / denom) if denom > 0 else 0.0
    macro_f1 = sum(per_class_f1.values()) / len(CLASSES)

    passed = (correct == total)
    reward = 1 if passed else 0
    write_result(
        log_dir,
        reward,
        {
            "status": "ok",
            "reward": reward,
            "exact_match": passed,
            "correct": correct,
            "total": total,
            "accuracy": round(acc, 4),
            "macro_f1": round(macro_f1, 4),
            "per_class_f1": {c: round(v, 4) for c, v in per_class_f1.items()},
            "mismatches": mismatches,
        },
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
