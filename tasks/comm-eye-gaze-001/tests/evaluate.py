#!/usr/bin/env python3
"""Strict verifier for comm-eye-gaze-001 (Harbor 1.4 §4.3 compliant)."""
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
    max_tol = float(gt["max_err_deg"])
    mean_tol = float(gt["mean_err_deg"])
    gt_q: dict = gt["queries"]

    if not isinstance(sub, dict) or set(sub.keys()) != {"queries"}:
        return fail("Top-level JSON must be an object with sole key 'queries'")
    sub_q = sub["queries"]
    if not isinstance(sub_q, dict) or set(sub_q.keys()) != set(gt_q.keys()):
        return fail("Key 'queries' must contain exact keys q_01..q_36")

    errs = []
    passed = 0
    failures = []
    for qid in sorted(gt_q.keys()):
        pt = sub_q[qid]
        if not (isinstance(pt, list) and len(pt) == 2 and is_finite_num(pt[0]) and is_finite_num(pt[1])):
            return fail(f"{qid}: invalid [azimuth_deg, elevation_deg] {pt!r}")
        az, el = float(pt[0]), float(pt[1])
        if not (-30.0 <= az <= 30.0 and -25.0 <= el <= 25.0):
            return fail(f"{qid}: gaze angles {[az, el]} out of valid bounds [-30,30]x[-25,25]")
        gaz, gel = gt_q[qid]
        e = math.hypot(az - gaz, el - gel)
        errs.append(e)
        if e <= max_tol:
            passed += 1
        else:
            failures.append({"query": qid, "err_deg": round(e, 2), "pred": [round(az, 2), round(el, 2)], "gt": [gaz, gel]})

    mean_e = sum(errs) / len(errs)
    max_e = max(errs)
    ok = (passed == len(gt_q)) and (mean_e <= mean_tol)
    return {
        "reward": 1 if ok else 0,
        "valid": True,
        "passed": passed,
        "total": len(gt_q),
        "mean_err_deg": round(mean_e, 3),
        "max_err_deg": round(max_e, 3),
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
