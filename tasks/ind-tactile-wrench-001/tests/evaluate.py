#!/usr/bin/env python3
"""Strict deterministic binary verifier for ind-tactile-wrench-001."""
import argparse
import json
import math
from pathlib import Path

BOUNDARY_EPS = 1e-9


def _reject_constant(val: str):
    raise ValueError(f"Non-standard JSON constant not allowed: {val}")


def _strict_pairs_hook(pairs):
    obj = {}
    norm_seen = set()
    for k, v in pairs:
        if k in obj:
            raise ValueError(f"Duplicate JSON object key: {k!r}")
        nk = k.strip()
        if nk in norm_seen:
            raise ValueError(f"Whitespace-colliding JSON key: {k!r}")
        norm_seen.add(nk)
        obj[k] = v
    return obj


def _parse_finite_float(val):
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        return None
    try:
        f = float(val)
    except (OverflowError, ValueError, TypeError):
        return None
    if not math.isfinite(f):
        return None
    return f


def _write_out(reward_path: Path, report_path: Path, reward: int, report: dict):
    reward_path.write_text(f"{int(reward)}\n", encoding="utf-8")
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", required=True)
    ap.add_argument("--pred", required=True)
    ap.add_argument("--reward", required=True)
    ap.add_argument("--report", required=True)
    args = ap.parse_args()

    gt = json.loads(Path(args.gt).read_text(encoding="utf-8"))
    gt_order = gt["ascending_normal_force_order"]
    gt_forces = gt["peak_normal_forces_n"]
    tol = gt["tolerances"]

    reward_p = Path(args.reward)
    report_p = Path(args.report)
    pred_p = Path(args.pred)

    if not pred_p.is_file():
        _write_out(reward_p, report_p, 0, {"error": "missing answer.json", "reward": 0})
        return

    try:
        raw_text = pred_p.read_text(encoding="utf-8")
        if not raw_text.strip():
            raise ValueError("empty answer.json")
        pred = json.loads(
            raw_text,
            object_pairs_hook=_strict_pairs_hook,
            parse_constant=_reject_constant,
        )
    except Exception as exc:
        _write_out(reward_p, report_p, 0, {"error": f"invalid json: {exc}", "reward": 0})
        return

    expected_top = {"ascending_normal_force_order", "peak_normal_forces_n"}
    if not isinstance(pred, dict) or set(pred.keys()) != expected_top:
        _write_out(reward_p, report_p, 0, {"error": f"top-level keys must be {sorted(expected_top)}", "reward": 0})
        return

    p_order = pred["ascending_normal_force_order"]
    p_forces = pred["peak_normal_forces_n"]
    if not isinstance(p_order, list) or len(p_order) != len(gt_order):
        _write_out(reward_p, report_p, 0, {"error": f"ascending_normal_force_order must be a {len(gt_order)}-element list", "reward": 0})
        return
    if not all(isinstance(x, str) for x in p_order):
        _write_out(reward_p, report_p, 0, {"error": "order elements must be strings", "reward": 0})
        return
    p_order_clean = [x.strip() for x in p_order]
    if set(p_order_clean) != set(gt_order):
        _write_out(reward_p, report_p, 0, {"error": f"order must be a valid permutation of {sorted(gt_order)}", "reward": 0})
        return

    if not isinstance(p_forces, dict) or set(p_forces.keys()) != set(gt_forces.keys()):
        _write_out(reward_p, report_p, 0, {"error": "peak_normal_forces_n keys mismatch", "reward": 0})
        return

    order_ok = (p_order_clean == gt_order)
    rel_errs = []
    clips_ok = True
    details = {}
    for cid, gval in gt_forces.items():
        pval = _parse_finite_float(p_forces[cid])
        if pval is None or pval < 0.0:
            _write_out(reward_p, report_p, 0, {"error": f"invalid force value for {cid}", "reward": 0})
            return
        abs_e = abs(pval - gval)
        rel_e = abs_e / max(abs(gval), 1e-9)
        rel_errs.append(rel_e)
        ok = (rel_e <= tol["per_clip_rel_max"] + BOUNDARY_EPS) or (
            abs_e <= tol["per_clip_abs_max_n"] + BOUNDARY_EPS
        )
        if not ok:
            clips_ok = False
        details[cid] = {"gt_n": gval, "pred_n": pval, "abs_err_n": abs_e, "rel_err": rel_e, "ok": ok}

    mre = sum(rel_errs) / len(rel_errs)
    mre_ok = mre <= tol["mre_max"] + BOUNDARY_EPS
    reward = 1 if (order_ok and mre_ok and clips_ok) else 0
    report = {
        "reward": reward,
        "order_exact_match": order_ok,
        "expected_order": gt_order,
        "pred_order": p_order_clean,
        "mre": mre,
        "mre_ok": mre_ok,
        "all_clips_within_tol": clips_ok,
        "per_clip": details,
    }
    _write_out(reward_p, report_p, reward, report)


if __name__ == "__main__":
    main()
