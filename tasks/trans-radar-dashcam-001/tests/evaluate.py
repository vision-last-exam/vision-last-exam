#!/usr/bin/env python3
"""Offline stdlib-only verifier for trans-radar-dashcam-001.

Strict binary reward {0, 1}:
  1 iff /workspace/answer.json is valid strict JSON (no duplicate keys, no NaN/Inf,
  exact top-level {"alignments": {...}} with exact camera IDs and exact field keys),
  all 12 camera IDs are matched in a 1-to-1 bijection to their exact ground-truth
  radar IDs, and every predicted heading_deg has circular angular error <= tol_deg
  (12.0 deg inclusive, unrounded).
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any


class StrictJSONError(ValueError):
    """Raised on duplicate keys or non-standard JSON numeric constants."""


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for k, v in pairs:
        if k in out:
            raise StrictJSONError(f"duplicate JSON object key: {k!r}")
        out[k] = v
    return out


def _reject_constant(token: str) -> Any:
    raise StrictJSONError(f"non-standard JSON numeric constant not allowed: {token!r}")


def _load_strict_json(path: Path) -> Any:
    raw = path.read_text(encoding="utf-8-sig")
    if not raw.strip():
        raise StrictJSONError("prediction file is empty")
    return json.loads(
        raw,
        object_pairs_hook=_reject_duplicate_keys,
        parse_constant=_reject_constant,
    )


def _safe_finite_float(val: Any) -> float | None:
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        return None
    try:
        f = float(val)
    except (OverflowError, ValueError, TypeError):
        return None
    if not math.isfinite(f):
        return None
    return f


def _circular_error_deg(pred_deg: float, gt_deg: float) -> float:
    d = abs((pred_deg - gt_deg) % 360.0)
    return min(d, 360.0 - d)


def _write_outputs(reward_path: Path, report_path: Path, reward: int, report: dict[str, Any]) -> None:
    reward_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    reward_path.write_text(f"{reward}\n", encoding="utf-8")
    # ensure_ascii=True prevents UnicodeEncodeError if a submission contains unpaired surrogates.
    report_path.write_text(json.dumps(report, indent=2, sort_keys=True, ensure_ascii=True) + "\n", encoding="utf-8")


def evaluate(gt_path: Path, pred_path: Path, reward_path: Path, report_path: Path) -> int:
    gt = _load_strict_json(gt_path)
    gt_align: dict[str, dict[str, Any]] = gt["alignments"]
    tol_deg = float(gt["tolerance"]["heading_deg"])
    expected_cams = sorted(gt_align.keys())
    expected_radars = sorted(v["radar_id"] for v in gt_align.values())
    n_total = len(expected_cams)

    report: dict[str, Any] = {
        "task_id": gt.get("task_id", "trans-radar-dashcam-001"),
        "n_total": n_total,
        "heading_tolerance_deg": tol_deg,
        "reward": 0,
        "valid_schema": False,
        "valid_bijection": False,
        "id_correct": 0,
        "heading_within_tol_given_id": 0,
        "joint_correct": 0,
        "errors": [],
        "per_item": {},
    }

    if not pred_path.is_file():
        report["errors"].append(f"missing prediction file: {pred_path}")
        _write_outputs(reward_path, report_path, 0, report)
        print("FAIL: missing prediction file")
        return 0

    try:
        pred = _load_strict_json(pred_path)
    except (StrictJSONError, json.JSONDecodeError, UnicodeDecodeError, ValueError, OSError) as exc:
        report["errors"].append(f"invalid JSON: {exc}")
        _write_outputs(reward_path, report_path, 0, report)
        print(f"FAIL: invalid JSON ({exc})")
        return 0

    if not isinstance(pred, dict):
        report["errors"].append(f"JSON root must be an object, got {type(pred).__name__}")
        _write_outputs(reward_path, report_path, 0, report)
        print("FAIL: JSON root is not an object")
        return 0

    if set(pred.keys()) != {"alignments"}:
        report["errors"].append(f"top-level keys must be exactly ['alignments'], got {sorted(pred.keys())}")
        _write_outputs(reward_path, report_path, 0, report)
        print("FAIL: invalid top-level keys")
        return 0

    alignments = pred["alignments"]
    if not isinstance(alignments, dict):
        report["errors"].append(f"'alignments' must be an object, got {type(alignments).__name__}")
        _write_outputs(reward_path, report_path, 0, report)
        print("FAIL: 'alignments' is not an object")
        return 0

    missing_cams = sorted(set(expected_cams) - set(alignments.keys()))
    extra_cams = sorted(set(alignments.keys()) - set(expected_cams))
    if missing_cams or extra_cams:
        if missing_cams:
            report["errors"].append(f"missing camera keys: {missing_cams}")
        if extra_cams:
            report["errors"].append(f"unexpected camera keys: {extra_cams}")
        _write_outputs(reward_path, report_path, 0, report)
        print("FAIL: camera key mismatch")
        return 0

    used_radars: list[str] = []
    schema_ok = True
    id_correct = 0
    heading_ok = 0
    joint_ok = 0
    matched_errs: list[float] = []

    for cam_id in expected_cams:
        entry = alignments[cam_id]
        gt_entry = gt_align[cam_id]
        gt_rid = str(gt_entry["radar_id"])
        gt_hdg = float(gt_entry["heading_deg"])

        if not isinstance(entry, dict) or set(entry.keys()) != {"radar_id", "heading_deg"}:
            schema_ok = False
            report["errors"].append(f"{cam_id}: entry must be object with exact keys ['heading_deg', 'radar_id']")
            report["per_item"][cam_id] = {"valid": False}
            continue

        pred_rid = entry["radar_id"]
        if not isinstance(pred_rid, str) or pred_rid not in expected_radars:
            schema_ok = False
            report["errors"].append(f"{cam_id}: invalid radar_id {pred_rid!r}")
            report["per_item"][cam_id] = {"valid": False, "pred_radar_id": pred_rid}
            continue

        pred_hdg = _safe_finite_float(entry["heading_deg"])
        if pred_hdg is None or not (0.0 <= pred_hdg <= 360.0):
            schema_ok = False
            report["errors"].append(f"{cam_id}: heading_deg must be a finite number in [0.0, 360.0]")
            report["per_item"][cam_id] = {"valid": False, "pred_radar_id": pred_rid}
            continue

        used_radars.append(pred_rid)
        is_id_match = pred_rid == gt_rid
        ang_err = _circular_error_deg(pred_hdg, gt_hdg) if is_id_match else None
        is_hdg_match = (ang_err is not None) and (ang_err <= tol_deg)
        is_joint = is_id_match and is_hdg_match

        if is_id_match:
            id_correct += 1
            matched_errs.append(ang_err)
        if is_hdg_match:
            heading_ok += 1
        if is_joint:
            joint_ok += 1

        report["per_item"][cam_id] = {
            "valid": True,
            "pred_radar_id": pred_rid,
            "gt_radar_id": gt_rid,
            "id_match": is_id_match,
            "pred_heading_deg": pred_hdg,
            "gt_heading_deg": gt_hdg,
            "heading_err_deg": round(ang_err, 4) if ang_err is not None else None,
            "joint_pass": is_joint,
        }

    bijection_ok = schema_ok and (len(used_radars) == n_total) and (sorted(used_radars) == expected_radars)
    if schema_ok and not bijection_ok:
        report["errors"].append("radar_id assignments do not form a 1-to-1 bijection over all 12 radar scans")

    passed = schema_ok and bijection_ok and (joint_ok == n_total)
    reward = 1 if passed else 0

    report["valid_schema"] = schema_ok
    report["valid_bijection"] = bijection_ok
    report["id_correct"] = id_correct
    report["heading_within_tol_given_id"] = heading_ok
    report["joint_correct"] = joint_ok
    report["mean_heading_err_matched_deg"] = (
        round(sum(matched_errs) / len(matched_errs), 4) if matched_errs else None
    )
    report["max_heading_err_matched_deg"] = round(max(matched_errs), 4) if matched_errs else None
    report["reward"] = reward

    _write_outputs(reward_path, report_path, reward, report)
    print(
        f"{'PASS' if passed else 'FAIL'}: reward={reward} "
        f"id={id_correct}/{n_total} joint={joint_ok}/{n_total} "
        f"bijection={bijection_ok} schema={schema_ok}"
    )
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", required=True, type=Path)
    ap.add_argument("--pred", required=True, type=Path)
    ap.add_argument("--reward", required=True, type=Path)
    ap.add_argument("--report", required=True, type=Path)
    args = ap.parse_args()
    return evaluate(args.gt, args.pred, args.reward, args.report)


if __name__ == "__main__":
    raise SystemExit(main())
