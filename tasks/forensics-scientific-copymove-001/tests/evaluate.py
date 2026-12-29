#!/usr/bin/env python3
"""Strict verifier for forensics-scientific-copymove-001 (Harbor 1.4 §4.3 compliant)."""
from __future__ import annotations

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

    return json.loads(raw, parse_constant=reject_const, object_pairs_hook=check_pairs)


def is_finite_num(v: object) -> bool:
    if type(v) not in (int, float):
        return False
    try:
        return math.isfinite(v)
    except OverflowError:
        return False


def evaluate(sub_path: Path, gt_path: Path) -> dict:
    if sub_path.is_symlink():
        return fail("Submission file must not be a symlink")
    if not sub_path.is_file():
        return fail(f"Submission file not found: {sub_path}")
    if sub_path.stat().st_size > MAX_SUBMISSION_BYTES:
        return fail("Submission file exceeds 1 MiB limit")

    try:
        raw = sub_path.read_text(encoding="utf-8")
        sub = strict_json_loads(raw)
    except Exception as exc:
        return fail(f"Invalid JSON: {exc}")

    gt = json.loads(gt_path.read_text(encoding="utf-8"))
    tol_px = float(gt["centroid_tol_px"])
    pad_px = float(gt["mask_pad_px"])
    gt_figs: dict = gt["figures"]

    if not isinstance(sub, dict) or set(sub.keys()) != {"figures"}:
        return fail("Top-level JSON must be an object with sole key 'figures'")
    sub_figs = sub["figures"]
    if not isinstance(sub_figs, dict) or set(sub_figs.keys()) != set(gt_figs.keys()):
        return fail(f"'figures' must contain exact {len(gt_figs)} keys ({sorted(gt_figs.keys())[0]}..{sorted(gt_figs.keys())[-1]})")

    cls_tp = cls_tn = cls_fp = cls_fn = 0
    loc_passed = 0
    forged_total = 0
    max_err = 0.0
    per_fig = {}

    for fid in sorted(gt_figs.keys()):
        g = gt_figs[fid]
        s = sub_figs[fid]
        if not isinstance(s, dict) or set(s.keys()) != {"forged", "regions"}:
            return fail(f"{fid}: entry must have exact keys 'forged' and 'regions'")
        sf = s["forged"]
        regs = s["regions"]
        if not isinstance(sf, bool):
            return fail(f"{fid}: 'forged' must be a JSON boolean")
        if not isinstance(regs, list):
            return fail(f"{fid}: 'regions' must be a list")

        W, H = float(g["width"]), float(g["height"])
        if not sf:
            if len(regs) != 0:
                return fail(f"{fid}: 'regions' must be [] when forged is false")
        else:
            if len(regs) != 2:
                return fail(f"{fid}: 'regions' must contain exact 2 [x, y] pairs when forged is true")
            for pt in regs:
                if not (isinstance(pt, list) and len(pt) == 2 and is_finite_num(pt[0]) and is_finite_num(pt[1])):
                    return fail(f"{fid}: invalid [x, y] coordinate {pt!r}")
                if not (0.0 <= float(pt[0]) <= W and 0.0 <= float(pt[1]) <= H):
                    return fail(f"{fid}: coordinate {pt!r} outside image bounds [0,{W}]x[0,{H}]")

        gf = bool(g["forged"])
        if gf:
            forged_total += 1
        if gf and sf:
            cls_tp += 1
            c0, c1 = g["components"][0], g["components"][1]
            p0 = (float(regs[0][0]), float(regs[0][1]))
            p1 = (float(regs[1][0]), float(regs[1][1]))

            def matches_comp(p: tuple[float, float], comp: dict) -> tuple[bool, float]:
                cx, cy = comp["centroid"]
                x0, y0, x1, y1 = comp["bbox"]
                d = math.hypot(p[0] - cx, p[1] - cy)
                in_box = (x0 - pad_px <= p[0] <= x1 + pad_px) and (y0 - pad_px <= p[1] <= y1 + pad_px)
                return (d <= tol_px and in_box), d

            ok00, d00 = matches_comp(p0, c0)
            ok11, d11 = matches_comp(p1, c1)
            ok01, d01 = matches_comp(p0, c1)
            ok10, d10 = matches_comp(p1, c0)

            pass_a = ok00 and ok11
            pass_b = ok01 and ok10
            err_a = max(d00, d11)
            err_b = max(d01, d10)
            if pass_a and pass_b:
                ok_loc, err = True, min(err_a, err_b)
            elif pass_a:
                ok_loc, err = True, err_a
            elif pass_b:
                ok_loc, err = True, err_b
            else:
                ok_loc, err = False, min(err_a, err_b)
            if ok_loc:
                loc_passed += 1
            max_err = max(max_err, err)
            per_fig[fid] = {"gt_forged": True, "pred_forged": True, "loc_pass": ok_loc, "max_err_px": round(err, 2)}
        elif (not gf) and (not sf):
            cls_tn += 1
            per_fig[fid] = {"gt_forged": False, "pred_forged": False, "loc_pass": True}
        elif (not gf) and sf:
            cls_fp += 1
            per_fig[fid] = {"gt_forged": False, "pred_forged": True, "loc_pass": False}
        else:
            cls_fn += 1
            per_fig[fid] = {"gt_forged": True, "pred_forged": False, "loc_pass": False}

    all_pass = (cls_fp == 0 and cls_fn == 0 and loc_passed == forged_total)
    return {
        "reward": 1 if all_pass else 0,
        "valid": True,
        "cls_tp": cls_tp,
        "cls_tn": cls_tn,
        "cls_fp": cls_fp,
        "cls_fn": cls_fn,
        "loc_passed": loc_passed,
        "forged_total": forged_total,
        "max_err_px": round(max_err, 2),
        "per_figure": per_fig,
    }


def main() -> None:
    gt_path = Path(__file__).resolve().parent / "gt.json"
    if len(sys.argv) == 4:
        sub_path = Path(sys.argv[1])
        rew_path = Path(sys.argv[2])
        rep_path = Path(sys.argv[3])
        rep = evaluate(sub_path, gt_path)
        rew_path.parent.mkdir(parents=True, exist_ok=True)
        rew_path.write_text(f"{rep['reward']}\n", encoding="utf-8")
        rep_path.write_text(json.dumps(rep, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(rep))
        return
    if len(sys.argv) == 3:
        sub_path = Path(sys.argv[1])
        gt_path = Path(sys.argv[2])
        rep = evaluate(sub_path, gt_path)
        print(json.dumps(rep))
        return

    ws = Path(os.environ.get("VLE_WORKSPACE_DIR", os.environ.get("WORKSPACE_DIR", "/workspace")))
    sub_path = ws / "answer.json"
    rep = evaluate(sub_path, gt_path)
    out_dir = Path(os.environ.get("VLE_LOG_DIR", "/logs/verifier"))
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "reward.txt").write_text(f"{rep['reward']}\n", encoding="utf-8")
    (out_dir / "report.json").write_text(json.dumps(rep, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(rep))


if __name__ == "__main__":
    main()
