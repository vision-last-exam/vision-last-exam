#!/usr/bin/env python3
"""Strict verifier for bio-flock-tracking-001 (Harbor 1.4 §4.3 compliant)."""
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
        sub = strict_json_loads(sub_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return fail(f"Invalid JSON: {exc}")

    gt = json.loads(gt_path.read_text(encoding="utf-8"))
    tol_px = float(gt["pos_tol_px"])
    pad_px = float(gt["box_pad_px"])
    gt_clips: dict = gt["clips"]

    if not isinstance(sub, dict) or set(sub.keys()) != {"clips"}:
        return fail("Top-level JSON must be an object with sole key 'clips'")
    sub_clips = sub["clips"]
    if not isinstance(sub_clips, dict) or set(sub_clips.keys()) != set(gt_clips.keys()):
        return fail("Key 'clips' must map exact clip IDs flock_01..flock_04")

    clips_passed = 0
    sheep_passed = 0
    sheep_total = 0
    max_err = 0.0
    failures = []
    per_clip = {}

    for fid in sorted(gt_clips.keys()):
        gc = gt_clips[fid]
        sc = sub_clips[fid]
        W, H = float(gc["width"]), float(gc["height"])
        gt_sh = gc["sheep"]
        if not isinstance(sc, dict) or set(sc.keys()) != set(gt_sh.keys()):
            return fail(f"{fid}: must contain exact sheep IDs {sorted(gt_sh.keys())}")
        c_ok = 0
        c_max = 0.0
        for sid in sorted(gt_sh.keys()):
            sheep_total += 1
            pt = sc[sid]
            if not (isinstance(pt, list) and len(pt) == 2 and is_finite_num(pt[0]) and is_finite_num(pt[1])):
                return fail(f"{fid}/{sid}: invalid coordinate {pt!r}")
            px, py = float(pt[0]), float(pt[1])
            if not (0.0 <= px <= W and 0.0 <= py <= H):
                return fail(f"{fid}/{sid}: coordinate out of bounds [0,{W}]x[0,{H}]")
            gx, gy = gt_sh[sid]["final_center"]
            bx, by, bw, bh = gt_sh[sid]["final_box"]
            err = math.hypot(px - gx, py - gy)
            in_box = (bx - pad_px <= px <= bx + bw + pad_px) and (by - pad_px <= py <= by + bh + pad_px)
            c_max = max(c_max, err)
            max_err = max(max_err, err)
            if err <= tol_px and in_box:
                c_ok += 1
                sheep_passed += 1
            else:
                failures.append({"clip": fid, "sheep": sid, "err_px": round(err, 2), "in_box": in_box, "pred": [round(px, 1), round(py, 1)], "gt": [gx, gy]})
        if c_ok == len(gt_sh):
            clips_passed += 1
        per_clip[fid] = {"pass": c_ok == len(gt_sh), "passed": c_ok, "total": len(gt_sh), "max_err_px": round(c_max, 2)}

    all_pass = (sheep_passed == sheep_total)
    return {
        "reward": 1 if all_pass else 0,
        "valid": True,
        "clips_passed": clips_passed,
        "clips_total": len(gt_clips),
        "sheep_passed": sheep_passed,
        "sheep_total": sheep_total,
        "max_err_px": round(max_err, 2),
        "per_clip": per_clip,
        "failures": failures[:12],
    }


def main() -> None:
    gt_path = Path(__file__).resolve().parent / "gt.json"
    if len(sys.argv) == 4:
        sub_path, rew_path, rep_path = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
        rep = evaluate(sub_path, gt_path)
        rew_path.parent.mkdir(parents=True, exist_ok=True)
        rew_path.write_text(f"{rep['reward']}\n", encoding="utf-8")
        rep_path.write_text(json.dumps(rep, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(rep))
        return
    if len(sys.argv) == 3:
        rep = evaluate(Path(sys.argv[1]), Path(sys.argv[2]))
        print(json.dumps(rep))
        return
    ws = Path(os.environ.get("VLE_WORKSPACE_DIR", os.environ.get("WORKSPACE_DIR", "/workspace")))
    rep = evaluate(ws / "answer.json", gt_path)
    logs = Path(os.environ.get("VLE_LOG_DIR", "/logs/verifier"))
    logs.mkdir(parents=True, exist_ok=True)
    (logs / "reward.txt").write_text(f"{rep['reward']}\n", encoding="utf-8")
    (logs / "report.json").write_text(json.dumps(rep, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(rep))


if __name__ == "__main__":
    main()
