#!/usr/bin/env python3
"""Offline deterministic binary {0, 1} grader for med-histology-stack-001 (3-section stack)."""

from __future__ import annotations

import argparse
import json
import sys
from decimal import Decimal
from pathlib import Path

MAX_PRED_BYTES = 1024 * 1024  # 1 MiB safety cap
REQUIRED_ITEM_KEYS = {
    "mid_id",
    "mid_chirality",
    "mid_ccw_deg",
    "ihc_id",
    "ihc_chirality",
    "ihc_ccw_deg",
}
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


def _validate_level_pose(
    entry: dict[str, object],
    prefix: str,
    rid: str,
    valid_ids: set[str],
    valid_chirs: set[str],
) -> tuple[tuple[str, str, Decimal] | None, str | None]:
    id_key = f"{prefix}_id"
    chir_key = f"{prefix}_chirality"
    ang_key = f"{prefix}_ccw_deg"
    tid = entry[id_key]
    chir = entry[chir_key]
    ang = entry[ang_key]
    if not isinstance(tid, str) or tid not in valid_ids:
        return None, f"Invalid {id_key} for '{rid}': {_sanitize_text(tid)!r}"
    if not isinstance(chir, str) or chir not in valid_chirs:
        return None, f"Invalid {chir_key} for '{rid}': {_sanitize_text(chir)!r}"
    if isinstance(ang, bool) or not isinstance(ang, (int, Decimal)):
        return None, f"Invalid {ang_key} type for '{rid}': {type(ang).__name__}"
    ang_dec = Decimal(ang) if isinstance(ang, int) else ang
    if not ang_dec.is_finite() or ang_dec < ZERO or ang_dec >= CIRCLE:
        return None, f"{ang_key} for '{rid}' must be finite in [0, 360) (got {ang_dec!r})"
    return (tid, chir, ang_dec), None


def _write_outputs(reward_path: Path, report_path: Path, reward: int, report: dict) -> None:
    reward_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    reward_path.write_text(f"{1 if reward == 1 else 0}\n", encoding="utf-8")
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")


def evaluate(gt_path: Path, pred_path: Path) -> tuple[int, dict]:
    gt = json.loads(gt_path.read_text(encoding="utf-8"), parse_float=Decimal)
    ref_ids: list[str] = list(gt["ref_ids"])
    valid_mid: set[str] = set(gt["mid_ids"])
    valid_ihc: set[str] = set(gt["ihc_ids"])
    valid_chirs: set[str] = set(gt["valid_chiralities"])
    tol_dec = Decimal(str(gt["angle_tolerance_deg"]))
    gt_map: dict[str, dict[str, object]] = gt["ground_truth"]
    total = len(ref_ids)

    base_report: dict[str, object] = {
        "task_id": gt["task_id"],
        "valid": False,
        "reward": 0,
        "error": None,
        "total_regions": total,
        "mid_pair_matches": 0,
        "mid_joint_matches": 0,
        "ihc_pair_matches": 0,
        "ihc_joint_matches": 0,
        "full_stack_exact_matches": 0,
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

    expected_keys = set(ref_ids)
    got_keys = set(pred.keys())
    if got_keys != expected_keys:
        missing = sorted(expected_keys - got_keys)
        extra = sorted(_sanitize_text(k) for k in (got_keys - expected_keys))
        base_report["error"] = f"Top-level key mismatch (missing={missing}, extra={extra})"
        return 0, base_report

    assigned_mid: list[str] = []
    assigned_ihc: list[str] = []
    parsed: dict[str, tuple[tuple[str, str, Decimal], tuple[str, str, Decimal]]] = {}

    for rid in ref_ids:
        entry = pred[rid]
        if not isinstance(entry, dict):
            base_report["error"] = f"'{rid}' must be a JSON object (got {type(entry).__name__})"
            return 0, base_report
        if set(entry.keys()) != REQUIRED_ITEM_KEYS:
            missing = sorted(REQUIRED_ITEM_KEYS - set(entry.keys()))
            extra = sorted(_sanitize_text(k) for k in (set(entry.keys()) - REQUIRED_ITEM_KEYS))
            base_report["error"] = f"Key mismatch in '{rid}' (missing={missing}, extra={extra})"
            return 0, base_report
        mid_pose, err = _validate_level_pose(entry, "mid", rid, valid_mid, valid_chirs)
        if err is not None or mid_pose is None:
            base_report["error"] = err
            return 0, base_report
        ihc_pose, err = _validate_level_pose(entry, "ihc", rid, valid_ihc, valid_chirs)
        if err is not None or ihc_pose is None:
            base_report["error"] = err
            return 0, base_report
        assigned_mid.append(mid_pose[0])
        assigned_ihc.append(ihc_pose[0])
        parsed[rid] = (mid_pose, ihc_pose)

    if len(set(assigned_mid)) != total:
        dups = sorted({m for m in assigned_mid if assigned_mid.count(m) > 1})
        base_report["error"] = f"Non-bijective prediction: duplicate mid_id assignment(s) {dups}"
        return 0, base_report
    if len(set(assigned_ihc)) != total:
        dups = sorted({m for m in assigned_ihc if assigned_ihc.count(m) > 1})
        base_report["error"] = f"Non-bijective prediction: duplicate ihc_id assignment(s) {dups}"
        return 0, base_report

    mid_pair_ok = 0
    mid_joint_ok = 0
    ihc_pair_ok = 0
    ihc_joint_ok = 0
    full_ok = 0
    per_item: dict[str, dict[str, object]] = {}

    for rid in ref_ids:
        (pm_id, pm_chir, pm_ang), (pi_id, pi_chir, pi_ang) = parsed[rid]
        g = gt_map[rid]
        gm_id = str(g["mid_id"])
        gm_chir = str(g["mid_chirality"])
        gm_ang = Decimal(str(g["mid_ccw_deg"]))
        gi_id = str(g["ihc_id"])
        gi_chir = str(g["ihc_chirality"])
        gi_ang = Decimal(str(g["ihc_ccw_deg"]))

        m_err = _circular_angle_error_exact(pm_ang, gm_ang)
        i_err = _circular_angle_error_exact(pi_ang, gi_ang)

        mp_ok = pm_id == gm_id
        mc_ok = pm_chir == gm_chir
        ma_ok = m_err <= tol_dec
        mj_ok = mp_ok and mc_ok and ma_ok

        ip_ok = pi_id == gi_id
        ic_ok = pi_chir == gi_chir
        ia_ok = i_err <= tol_dec
        ij_ok = ip_ok and ic_ok and ia_ok

        stack_ok = mj_ok and ij_ok
        if mp_ok:
            mid_pair_ok += 1
        if mj_ok:
            mid_joint_ok += 1
        if ip_ok:
            ihc_pair_ok += 1
        if ij_ok:
            ihc_joint_ok += 1
        if stack_ok:
            full_ok += 1

        per_item[rid] = {
            "pred_mid_id": pm_id,
            "gt_mid_id": gm_id,
            "pred_mid_chirality": pm_chir,
            "gt_mid_chirality": gm_chir,
            "pred_mid_ccw_deg": float(pm_ang),
            "gt_mid_ccw_deg": float(gm_ang),
            "mid_angle_error_deg": round(float(m_err), 3),
            "mid_pair_correct": mp_ok,
            "mid_chirality_correct": mc_ok,
            "mid_angle_correct": ma_ok,
            "mid_joint_correct": mj_ok,
            "pred_ihc_id": pi_id,
            "gt_ihc_id": gi_id,
            "pred_ihc_chirality": pi_chir,
            "gt_ihc_chirality": gi_chir,
            "pred_ihc_ccw_deg": float(pi_ang),
            "gt_ihc_ccw_deg": float(gi_ang),
            "ihc_angle_error_deg": round(float(i_err), 3),
            "ihc_pair_correct": ip_ok,
            "ihc_chirality_correct": ic_ok,
            "ihc_angle_correct": ia_ok,
            "ihc_joint_correct": ij_ok,
            "full_stack_correct": stack_ok,
        }

    reward = 1 if full_ok == total else 0
    report = {
        "task_id": gt["task_id"],
        "valid": True,
        "reward": reward,
        "error": None,
        "total_regions": total,
        "angle_tolerance_deg": float(tol_dec),
        "mid_pair_matches": mid_pair_ok,
        "mid_pair_accuracy": round(mid_pair_ok / total, 4),
        "mid_joint_matches": mid_joint_ok,
        "mid_joint_accuracy": round(mid_joint_ok / total, 4),
        "ihc_pair_matches": ihc_pair_ok,
        "ihc_pair_accuracy": round(ihc_pair_ok / total, 4),
        "ihc_joint_matches": ihc_joint_ok,
        "ihc_joint_accuracy": round(ihc_joint_ok / total, 4),
        "full_stack_exact_matches": full_ok,
        "full_stack_accuracy": round(full_ok / total, 4),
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
            "task_id": "med-histology-stack-001",
            "valid": False,
            "reward": 0,
            "error": f"Unexpected evaluator error: {_sanitize_text(exc)}",
        }

    _write_outputs(args.reward, args.report, reward, report)
    if report.get("valid"):
        print(
            f"med-histology-stack-001: mid_pair={report['mid_pair_matches']}/{report['total_regions']}, "
            f"mid_joint={report['mid_joint_matches']}/{report['total_regions']}, "
            f"ihc_pair={report['ihc_pair_matches']}/{report['total_regions']}, "
            f"ihc_joint={report['ihc_joint_matches']}/{report['total_regions']}, "
            f"full_stack={report['full_stack_exact_matches']}/{report['total_regions']} "
            f"({report['full_stack_accuracy']*100:.1f}%), reward={reward}"
        )
    else:
        print(f"med-histology-stack-001: INVALID ({report.get('error')}), reward=0")
    return 0


if __name__ == "__main__":
    sys.exit(main())
