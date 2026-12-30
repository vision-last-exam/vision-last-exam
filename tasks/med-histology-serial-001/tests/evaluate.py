#!/usr/bin/env python3
"""Offline deterministic binary {0, 1} grader for med-histology-serial-001."""

from __future__ import annotations

import argparse
import json
import sys
from decimal import Decimal
from pathlib import Path

MAX_PRED_BYTES = 1024 * 1024  # 1 MiB safety cap
REQUIRED_ITEM_KEYS = {"ihc_id", "chirality", "ccw_deg"}
ZERO = Decimal("0")
CIRCLE = Decimal("360")


def _sanitize_text(val: object) -> str:
    """Ensure diagnostic text is valid UTF-8 with no unpaired surrogates."""
    return str(val).encode("utf-8", errors="replace").decode("utf-8")


def _strict_pairs_hook(pairs: list[tuple[str, object]]) -> dict[str, object]:
    """Reject duplicate JSON object keys, whitespace-padded keys, and stripped-key collisions."""
    out: dict[str, object] = {}
    seen_stripped: set[str] = set()
    for raw_k, v in pairs:
        if raw_k in out:
            raise ValueError(f"Duplicate JSON key: {_sanitize_text(raw_k)!r}")
        stripped = raw_k.strip()
        if stripped != raw_k:
            raise ValueError(f"Whitespace-padded JSON key not allowed: {_sanitize_text(raw_k)!r}")
        if stripped in seen_stripped:
            raise ValueError(f"Whitespace-colliding JSON key: {_sanitize_text(raw_k)!r}")
        seen_stripped.add(stripped)
        out[raw_k] = v
    return out


def _reject_constant(token: str) -> object:
    raise ValueError(f"Non-standard JSON constant not allowed: {token}")


def _parse_strict_json(raw_text: str) -> object:
    return json.loads(
        raw_text,
        object_pairs_hook=_strict_pairs_hook,
        parse_float=Decimal,
        parse_constant=_reject_constant,
    )


def _circular_angle_error_exact(pred_deg: Decimal, gt_deg: Decimal) -> Decimal:
    """Exact decimal circular angular distance in [0, 180] without float boundary drift."""
    diff = abs(pred_deg - gt_deg) % CIRCLE
    return min(diff, CIRCLE - diff)


def _write_outputs(reward_path: Path, report_path: Path, reward: int, report: dict) -> None:
    reward_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    reward_path.write_text(f"{1 if reward == 1 else 0}\n", encoding="utf-8")
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")


def evaluate(gt_path: Path, pred_path: Path) -> tuple[int, dict]:
    gt = json.loads(gt_path.read_text(encoding="utf-8"), parse_float=Decimal)
    hes_ids: list[str] = list(gt["hes_ids"])
    valid_ihc: set[str] = set(gt["ihc_ids"])
    valid_chirs: set[str] = set(gt["valid_chiralities"])
    tol_dec = Decimal(str(gt["angle_tolerance_deg"]))
    gt_map: dict[str, dict[str, object]] = gt["ground_truth"]
    total = len(hes_ids)

    base_report: dict[str, object] = {
        "task_id": gt["task_id"],
        "valid": False,
        "reward": 0,
        "error": None,
        "total_pairs": total,
        "pair_matches": 0,
        "pair_chirality_matches": 0,
        "joint_exact_matches": 0,
        "per_item": {},
    }

    if pred_path.is_symlink():
        base_report["error"] = "Prediction path must be a regular file, not a symlink"
        return 0, base_report
    if not pred_path.is_file():
        base_report["error"] = f"Prediction file not found: {pred_path}"
        return 0, base_report

    try:
        size_bytes = pred_path.stat().st_size
    except OSError as exc:
        base_report["error"] = f"Cannot stat prediction file: {_sanitize_text(exc)}"
        return 0, base_report
    if size_bytes == 0:
        base_report["error"] = "Prediction file is empty"
        return 0, base_report
    if size_bytes > MAX_PRED_BYTES:
        base_report["error"] = f"Prediction file exceeds {MAX_PRED_BYTES} byte limit ({size_bytes} bytes)"
        return 0, base_report

    try:
        raw_text = pred_path.read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        base_report["error"] = f"Failed to read UTF-8 prediction file: {_sanitize_text(exc)}"
        return 0, base_report

    try:
        pred = _parse_strict_json(raw_text)
    except Exception as exc:
        base_report["error"] = f"Invalid JSON: {_sanitize_text(exc)}"
        return 0, base_report

    if not isinstance(pred, dict):
        base_report["error"] = f"Root JSON value must be an object (got {type(pred).__name__})"
        return 0, base_report

    expected_keys = set(hes_ids)
    got_keys = set(pred.keys())
    if got_keys != expected_keys:
        missing = sorted(expected_keys - got_keys)
        extra = sorted(_sanitize_text(k) for k in (got_keys - expected_keys))
        base_report["error"] = f"Top-level key mismatch (missing={missing}, extra={extra})"
        return 0, base_report

    assigned_ihc: list[str] = []
    parsed: dict[str, tuple[str, str, Decimal]] = {}

    for hid in hes_ids:
        entry = pred[hid]
        if not isinstance(entry, dict):
            base_report["error"] = f"'{hid}' must be a JSON object (got {type(entry).__name__})"
            return 0, base_report
        if set(entry.keys()) != REQUIRED_ITEM_KEYS:
            missing = sorted(REQUIRED_ITEM_KEYS - set(entry.keys()))
            extra = sorted(_sanitize_text(k) for k in (set(entry.keys()) - REQUIRED_ITEM_KEYS))
            base_report["error"] = f"Key mismatch in '{hid}' (missing={missing}, extra={extra})"
            return 0, base_report
        iid = entry["ihc_id"]
        chir = entry["chirality"]
        ang = entry["ccw_deg"]
        if not isinstance(iid, str) or iid not in valid_ihc:
            base_report["error"] = f"Invalid ihc_id for '{hid}': {_sanitize_text(iid)!r}"
            return 0, base_report
        if not isinstance(chir, str) or chir not in valid_chirs:
            base_report["error"] = f"Invalid chirality for '{hid}': {_sanitize_text(chir)!r}"
            return 0, base_report
        if isinstance(ang, bool) or not isinstance(ang, (int, Decimal)):
            base_report["error"] = f"Invalid ccw_deg type for '{hid}': {type(ang).__name__}"
            return 0, base_report
        ang_dec = Decimal(ang) if isinstance(ang, int) else ang
        if not ang_dec.is_finite() or ang_dec < ZERO or ang_dec >= CIRCLE:
            base_report["error"] = f"ccw_deg for '{hid}' must be finite in [0, 360) (got {ang_dec!r})"
            return 0, base_report
        assigned_ihc.append(iid)
        parsed[hid] = (iid, chir, ang_dec)

    if len(set(assigned_ihc)) != total:
        dups = sorted({m for m in assigned_ihc if assigned_ihc.count(m) > 1})
        base_report["error"] = f"Non-bijective prediction: duplicate ihc_id assignment(s) {dups}"
        return 0, base_report

    pair_ok = 0
    pair_chir_ok = 0
    joint_ok = 0
    per_item: dict[str, dict[str, object]] = {}

    for hid in hes_ids:
        pred_iid, pred_chir, pred_ang = parsed[hid]
        gt_iid = str(gt_map[hid]["ihc_id"])
        gt_chir = str(gt_map[hid]["chirality"])
        gt_ang = Decimal(str(gt_map[hid]["ccw_deg"]))
        ang_err = _circular_angle_error_exact(pred_ang, gt_ang)
        m_match = pred_iid == gt_iid
        c_match = pred_chir == gt_chir
        a_match = ang_err <= tol_dec
        pc_match = m_match and c_match
        j_match = pc_match and a_match
        if m_match:
            pair_ok += 1
        if pc_match:
            pair_chir_ok += 1
        if j_match:
            joint_ok += 1
        per_item[hid] = {
            "pred_ihc_id": pred_iid,
            "gt_ihc_id": gt_iid,
            "pred_chirality": pred_chir,
            "gt_chirality": gt_chir,
            "pred_ccw_deg": float(pred_ang),
            "gt_ccw_deg": float(gt_ang),
            "angle_error_deg": round(float(ang_err), 3),
            "pair_correct": m_match,
            "chirality_correct": c_match,
            "angle_correct": a_match,
            "joint_correct": j_match,
        }

    reward = 1 if joint_ok == total else 0
    report = {
        "task_id": gt["task_id"],
        "valid": True,
        "reward": reward,
        "error": None,
        "total_pairs": total,
        "angle_tolerance_deg": float(tol_dec),
        "pair_matches": pair_ok,
        "pair_accuracy": round(pair_ok / total, 4),
        "pair_chirality_matches": pair_chir_ok,
        "pair_chirality_accuracy": round(pair_chir_ok / total, 4),
        "joint_exact_matches": joint_ok,
        "joint_accuracy": round(joint_ok / total, 4),
        "per_item": per_item,
    }
    return reward, report


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--gt", type=Path, required=True)
    ap.add_argument("--pred", type=Path, required=True)
    ap.add_argument("--reward", type=Path, required=True)
    ap.add_argument("--report", type=Path, required=True)
    args = ap.parse_args()

    try:
        reward, report = evaluate(args.gt, args.pred)
    except Exception as exc:  # pragma: no cover - ultimate safety net
        reward = 0
        report = {
            "task_id": "med-histology-serial-001",
            "valid": False,
            "reward": 0,
            "error": f"Unexpected evaluator error: {_sanitize_text(exc)}",
        }

    _write_outputs(args.reward, args.report, reward, report)
    if report.get("valid"):
        print(
            f"med-histology-serial-001: pair={report['pair_matches']}/{report['total_pairs']} "
            f"({report['pair_accuracy']*100:.1f}%), pair+chir={report['pair_chirality_matches']}/{report['total_pairs']} "
            f"({report['pair_chirality_accuracy']*100:.1f}%), joint={report['joint_exact_matches']}/{report['total_pairs']} "
            f"({report['joint_accuracy']*100:.1f}%), reward={reward}"
        )
    else:
        print(f"med-histology-serial-001: INVALID ({report.get('error')}), reward=0")
    return 0


if __name__ == "__main__":
    sys.exit(main())
