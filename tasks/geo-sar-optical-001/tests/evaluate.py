#!/usr/bin/env python3
"""Pure-stdlib Decimal strict verifier for geo-sar-optical-001 (4-DoF similarity, TASK_DESIGN.md §4.3)."""
from __future__ import annotations

import json
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

MAX_SUBMISSION_BYTES = 1_048_576
D_ZERO = Decimal("0")
D_360 = Decimal("360")
D_SCALE_MAX = Decimal("4")


def fail(msg: str) -> tuple[int, dict]:
    return 0, {"reward": 0, "valid": False, "error": msg}


def strict_json_loads(raw: str) -> object:
    def reject_const(tok: str) -> None:
        raise ValueError(f"Non-standard JSON constant: {tok!r}")

    def check_pairs(pairs: list[tuple[str, object]]) -> dict[str, object]:
        out: dict[str, object] = {}
        seen_norm: set[str] = set()
        for k, v in pairs:
            if k in out:
                raise ValueError(f"Duplicate JSON key: {k!r}")
            kn = k.strip()
            if kn in seen_norm:
                raise ValueError(f"Whitespace-colliding JSON key: {k!r}")
            seen_norm.add(kn)
            out[k] = v
        return out

    return json.loads(
        raw,
        parse_float=Decimal,
        parse_int=Decimal,
        parse_constant=reject_const,
        object_pairs_hook=check_pairs,
    )


def parse_finite_decimal(val: object) -> Decimal | None:
    if isinstance(val, bool) or not isinstance(val, Decimal):
        return None
    if not val.is_finite():
        return None
    try:
        if val != D_ZERO and abs(val.adjusted()) > 50:
            return None
    except (InvalidOperation, ValueError):
        return None
    return val


def grade(sub_path: Path, gt_path: Path) -> tuple[int, dict]:
    if sub_path.is_symlink():
        return fail("Submission file must not be a symlink")
    if not sub_path.is_file():
        return fail(f"Submission file not found: {sub_path}")
    if sub_path.stat().st_size > MAX_SUBMISSION_BYTES:
        return fail("Submission file exceeds 1 MiB limit")

    try:
        raw = sub_path.read_text(encoding="utf-8")
    except Exception as exc:
        return fail(f"UTF-8 read error: {exc}")

    try:
        sub = strict_json_loads(raw)
    except Exception as exc:
        return fail(f"Invalid JSON: {exc}")

    gt = json.loads(gt_path.read_text(encoding="utf-8"), parse_float=Decimal, parse_int=Decimal)
    W = Decimal(gt["optical_width"])
    H = Decimal(gt["optical_height"])
    tol_px = Decimal(gt["center_tol_px"])
    tol_px_sq = tol_px * tol_px
    tol_deg = Decimal(gt["angle_tol_deg"])
    tol_scale = Decimal(gt["scale_tol"])
    gt_q: dict[str, dict] = gt["queries"]
    expected_sars = set(gt_q.keys())
    expected_opts = {v["optical_id"] for v in gt_q.values()}

    if not isinstance(sub, dict) or set(sub.keys()) != {"queries"}:
        return fail("Top-level JSON must be an object with sole key 'queries'")
    sub_q = sub["queries"]
    if not isinstance(sub_q, dict) or set(sub_q.keys()) != expected_sars:
        return fail("Key 'queries' must map exact keys sar_01..sar_16")

    seen_opts: set[str] = set()
    parsed: dict[str, tuple[str, Decimal, Decimal, Decimal, Decimal]] = {}
    for sid in sorted(expected_sars):
        item = sub_q[sid]
        if not isinstance(item, dict) or set(item.keys()) != {"optical_id", "center", "angle_deg", "scale"}:
            return fail(f"{sid}: must have exact keys optical_id, center, angle_deg, scale")
        oid = item["optical_id"]
        if not isinstance(oid, str) or oid not in expected_opts:
            return fail(f"{sid}.optical_id invalid: {oid!r}")
        if oid in seen_opts:
            return fail(f"Duplicate optical_id {oid!r}: bijection violated")
        seen_opts.add(oid)

        ctr = item["center"]
        if not isinstance(ctr, list) or len(ctr) != 2:
            return fail(f"{sid}.center must be a 2-element list [cx, cy]")
        cx = parse_finite_decimal(ctr[0])
        cy = parse_finite_decimal(ctr[1])
        if cx is None or cy is None:
            return fail(f"{sid}.center contains non-finite or non-numeric coordinate")
        if not (D_ZERO <= cx <= W and D_ZERO <= cy <= H):
            return fail(f"{sid}.center out of bounds [0,{W}]x[0,{H}]")

        ang = parse_finite_decimal(item["angle_deg"])
        if ang is None:
            return fail(f"{sid}.angle_deg must be a finite number")
        if not (D_ZERO <= ang < D_360):
            return fail(f"{sid}.angle_deg out of range [0, 360)")

        sc = parse_finite_decimal(item["scale"])
        if sc is None:
            return fail(f"{sid}.scale must be a finite number")
        if not (D_ZERO < sc <= D_SCALE_MAX):
            return fail(f"{sid}.scale out of range (0, 4.0]")

        parsed[sid] = (oid, cx, cy, ang, sc)

    if seen_opts != expected_opts:
        return fail("Bijection incomplete: optical_id set mismatch")

    id_correct = 0
    all_passed = 0
    max_center_err = Decimal("0")
    max_angle_err = Decimal("0")
    max_scale_err = Decimal("0")
    per_query = {}

    for sid in sorted(expected_sars):
        p_oid, p_cx, p_cy, p_ang, p_sc = parsed[sid]
        g = gt_q[sid]
        g_oid = g["optical_id"]
        g_cx, g_cy = Decimal(g["center"][0]), Decimal(g["center"][1])
        g_ang = Decimal(g["angle_deg"])
        g_sc = Decimal(g["scale"])

        id_ok = (p_oid == g_oid)
        if id_ok:
            id_correct += 1
            dx = p_cx - g_cx
            dy = p_cy - g_cy
            dist_sq = dx * dx + dy * dy
            pos_ok = dist_sq <= tol_px_sq
            diff_raw = abs(p_ang - g_ang)
            ang_diff = min(diff_raw, D_360 - diff_raw)
            ang_ok = ang_diff <= tol_deg
            sc_diff = abs(p_sc - g_sc)
            sc_ok = sc_diff <= tol_scale
            dist_val = dist_sq.sqrt()
            if dist_val > max_center_err:
                max_center_err = dist_val
            if ang_diff > max_angle_err:
                max_angle_err = ang_diff
            if sc_diff > max_scale_err:
                max_scale_err = sc_diff
            q_pass = pos_ok and ang_ok and sc_ok
            per_query[sid] = {
                "pass": q_pass,
                "id_ok": True,
                "pos_ok": pos_ok,
                "ang_ok": ang_ok,
                "scale_ok": sc_ok,
                "center_err_px": round(float(dist_val), 2),
                "angle_err_deg": round(float(ang_diff), 2),
                "scale_err": round(float(sc_diff), 3),
            }
        else:
            q_pass = False
            per_query[sid] = {
                "pass": False,
                "id_ok": False,
                "pos_ok": False,
                "ang_ok": False,
                "scale_ok": False,
            }
        if q_pass:
            all_passed += 1

    reward = 1 if all_passed == len(expected_sars) else 0
    return reward, {
        "reward": reward,
        "valid": True,
        "queries_passed": all_passed,
        "queries_total": len(expected_sars),
        "id_correct": id_correct,
        "max_center_err_px": round(float(max_center_err), 2),
        "max_angle_err_deg": round(float(max_angle_err), 2),
        "max_scale_err": round(float(max_scale_err), 3),
        "per_query": per_query,
    }


def main() -> None:
    if len(sys.argv) != 4:
        print("Usage: evaluate.py <answer.json> <reward.txt> <report.json>", file=sys.stderr)
        sys.exit(2)
    ans_p, rew_p, rep_p = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    gt_p = Path(__file__).resolve().parent / "ground_truth.json"
    rew_p.parent.mkdir(parents=True, exist_ok=True)
    rep_p.parent.mkdir(parents=True, exist_ok=True)
    try:
        reward, report = grade(ans_p, gt_p)
    except Exception as exc:
        reward, report = 0, {"reward": 0, "valid": False, "error": f"Unexpected verifier error: {exc}"}
    rew_p.write_text(f"{reward}\n", encoding="utf-8")
    rep_p.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    sys.exit(0)


if __name__ == "__main__":
    main()
