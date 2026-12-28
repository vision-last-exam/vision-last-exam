#!/usr/bin/env python3
"""Strict verifier for sport-peloton-tracking-001 (Harbor 1.4 §4.3 compliant)."""
from __future__ import annotations

from decimal import Decimal, localcontext
import json
import math
import os
import sys
from pathlib import Path

MAX_SUBMISSION_BYTES = 1 * 1024 * 1024


def fail(msg: str) -> dict:
    return {"reward": 0, "valid": False, "error": msg}


def strict_json_loads(raw: str) -> object:
    def reject_const(val: str) -> None:
        raise ValueError(f"Non-standard JSON constant: {val}")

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


def is_finite_decimal(v: object) -> bool:
    return type(v) is Decimal and v.is_finite()


def sq_dist(a: tuple[Decimal, Decimal], b: tuple[Decimal, Decimal]) -> Decimal:
    dx = a[0] - b[0]
    dy = a[1] - b[1]
    return dx * dx + dy * dy


def evaluate(sub_path: Path, gt_path: Path) -> dict:
    if sub_path.is_symlink():
        return fail("Submission file must not be a symlink")
    if not sub_path.is_file():
        return fail(f"Submission file not found: {sub_path}")
    if sub_path.stat().st_size > MAX_SUBMISSION_BYTES:
        return fail("Submission file exceeds 1 MiB limit")

    try:
        with localcontext() as ctx:
            ctx.prec = 64
            sub = strict_json_loads(sub_path.read_text(encoding="utf-8"))
            gt = json.loads(
                gt_path.read_text(encoding="utf-8"),
                parse_float=Decimal,
                parse_int=Decimal,
            )
            tol_px = gt["pos_tol_px"]
            tol_sq = tol_px * tol_px
            W, H = gt["width"], gt["height"]
            gt_riders: dict = gt["riders"]

            if type(sub) is not dict or set(sub.keys()) != {"riders"}:
                return fail("Top-level JSON must be an object with sole key 'riders'")
            sub_riders = sub["riders"]
            if type(sub_riders) is not dict or set(sub_riders.keys()) != set(gt_riders.keys()):
                return fail("Key 'riders' must contain exact keys rider_01..rider_14")

            pts: dict[str, dict[str, tuple[Decimal, Decimal]]] = {}
            for rid in sorted(gt_riders.keys()):
                sr = sub_riders[rid]
                if type(sr) is not dict or set(sr.keys()) != {"mid_center", "final_center"}:
                    return fail(f"{rid}: must contain exact keys 'mid_center' and 'final_center'")
                pts[rid] = {}
                for ck in ("mid_center", "final_center"):
                    pt = sr[ck]
                    if not (
                        type(pt) is list
                        and len(pt) == 2
                        and is_finite_decimal(pt[0])
                        and is_finite_decimal(pt[1])
                    ):
                        return fail(f"{rid}/{ck}: invalid coordinate")
                    if not (Decimal(0) <= pt[0] <= W and Decimal(0) <= pt[1] <= H):
                        return fail(f"{rid}/{ck}: coordinate out of bounds [0,{W}]x[0,{H}]")
                    pts[rid][ck] = (pt[0], pt[1])

            riders_passed = 0
            checks_passed = 0
            max_mid = 0.0
            max_end = 0.0
            failures = []

            for rid in sorted(gt_riders.keys()):
                gr = gt_riders[rid]
                ok_map = {}
                errs = {}
                voronoi_ok = {}
                for ck in ("mid_center", "final_center"):
                    own_gt = (gr[ck][0], gr[ck][1])
                    p = pts[rid][ck]
                    own_sq = sq_dist(p, own_gt)
                    nearest_other_sq = min(
                        sq_dist(p, (gt_riders[oid][ck][0], gt_riders[oid][ck][1]))
                        for oid in gt_riders
                        if oid != rid
                    )
                    # Enforce both radius bound (inclusive) and strict Voronoi ownership
                    # among the 14 seeded riders to make acceptance regions pairwise disjoint.
                    closer_to_own = own_sq < nearest_other_sq
                    passed_ck = (own_sq <= tol_sq) and closer_to_own
                    ok_map[ck] = passed_ck
                    voronoi_ok[ck] = closer_to_own
                    errs[ck] = math.sqrt(float(own_sq))
                    if passed_ck:
                        checks_passed += 1

                max_mid = max(max_mid, errs["mid_center"])
                max_end = max(max_end, errs["final_center"])
                if ok_map["mid_center"] and ok_map["final_center"]:
                    riders_passed += 1
                else:
                    failures.append({
                        "rider": rid,
                        "mid_err_px": round(errs["mid_center"], 2),
                        "final_err_px": round(errs["final_center"], 2),
                        "mid_nearest_own": voronoi_ok["mid_center"],
                        "final_nearest_own": voronoi_ok["final_center"],
                    })

            return {
                "reward": 1 if riders_passed == len(gt_riders) else 0,
                "valid": True,
                "riders_passed": riders_passed,
                "riders_total": len(gt_riders),
                "checks_passed": checks_passed,
                "checks_total": len(gt_riders) * 2,
                "max_mid_err_px": round(max_mid, 2),
                "max_final_err_px": round(max_end, 2),
                "failures": failures[:12],
            }
    except (OSError, ValueError, TypeError, ArithmeticError, RecursionError) as exc:
        return fail(f"Invalid submission: {str(exc)[:200]}")


def main() -> None:
    gt_path = Path(__file__).resolve().parent / "gt.json"
    if len(sys.argv) == 4:
        sub_path, rew_path, rep_path = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
        rep = evaluate(sub_path, gt_path)
        rew_path.parent.mkdir(parents=True, exist_ok=True)
        rew_path.write_text(f"{rep['reward']}\n", encoding="utf-8")
        rep_path.write_text(json.dumps(rep, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        print(json.dumps(rep, allow_nan=False))
        return
    if len(sys.argv) == 3:
        print(json.dumps(evaluate(Path(sys.argv[1]), Path(sys.argv[2])), allow_nan=False))
        return
    ws = Path(os.environ.get("VLE_WORKSPACE_DIR", os.environ.get("WORKSPACE_DIR", "/workspace")))
    rep = evaluate(ws / "answer.json", gt_path)
    logs = Path(os.environ.get("VLE_LOG_DIR", "/logs/verifier"))
    logs.mkdir(parents=True, exist_ok=True)
    (logs / "reward.txt").write_text(f"{rep['reward']}\n", encoding="utf-8")
    (logs / "report.json").write_text(json.dumps(rep, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps(rep, allow_nan=False))


if __name__ == "__main__":
    main()
