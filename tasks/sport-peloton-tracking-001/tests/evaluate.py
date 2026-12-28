#!/usr/bin/env python3
"""Strict verifier for sport-peloton-tracking-001 (Harbor 1.4 §4.3 compliant)."""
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
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(float(v))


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
    W, H = float(gt["width"]), float(gt["height"])
    gt_riders: dict = gt["riders"]

    if not isinstance(sub, dict) or set(sub.keys()) != {"riders"}:
        return fail("Top-level JSON must be an object with sole key 'riders'")
    sub_riders = sub["riders"]
    if not isinstance(sub_riders, dict) or set(sub_riders.keys()) != set(gt_riders.keys()):
        return fail("Key 'riders' must contain exact keys rider_01..rider_14")

    riders_passed = 0
    checks_passed = 0
    max_mid = 0.0
    max_end = 0.0
    failures = []

    for rid in sorted(gt_riders.keys()):
        gr = gt_riders[rid]
        sr = sub_riders[rid]
        if not isinstance(sr, dict) or set(sr.keys()) != {"mid_center", "final_center"}:
            return fail(f"{rid}: must contain exact keys 'mid_center' and 'final_center'")
        for ck in ("mid_center", "final_center"):
            pt = sr[ck]
            if not (isinstance(pt, list) and len(pt) == 2 and is_finite_num(pt[0]) and is_finite_num(pt[1])):
                return fail(f"{rid}/{ck}: invalid coordinate {pt!r}")
            if not (0.0 <= float(pt[0]) <= W and 0.0 <= float(pt[1]) <= H):
                return fail(f"{rid}/{ck}: coordinate out of bounds [0,{W}]x[0,{H}]")

        em = math.hypot(float(sr["mid_center"][0]) - gr["mid_center"][0], float(sr["mid_center"][1]) - gr["mid_center"][1])
        ee = math.hypot(float(sr["final_center"][0]) - gr["final_center"][0], float(sr["final_center"][1]) - gr["final_center"][1])
        max_mid = max(max_mid, em)
        max_end = max(max_end, ee)
        if em <= tol_px:
            checks_passed += 1
        if ee <= tol_px:
            checks_passed += 1
        if em <= tol_px and ee <= tol_px:
            riders_passed += 1
        else:
            failures.append({
                "rider": rid,
                "mid_err_px": round(em, 2),
                "final_err_px": round(ee, 2),
                "pred_final": sr["final_center"],
                "gt_final": gr["final_center"],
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
        print(json.dumps(evaluate(Path(sys.argv[1]), Path(sys.argv[2]))))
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
