#!/usr/bin/env python3
"""Strict, robustness-hardened verifier for art-pompeii-fresco-001."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

TOP_KEYS = ("panel_a", "panel_b")
POSE_KEYS = ("angle_deg", "dx", "dy")
ANGLE_TOL_DEG = 15.0
POS_TOL_PX = 45.0
MAX_ABS_COORD = 1e6


def _reject_constant(val: str):
    raise ValueError(f"Non-standard JSON constant not allowed: {val}")


def _strict_object_pairs_hook(pairs: list[tuple[str, object]]) -> dict[str, object]:
    obj: dict[str, object] = {}
    norm_seen: set[str] = set()
    for k, v in pairs:
        if not isinstance(k, str):
            raise ValueError("Object key must be string")
        if k in obj:
            raise ValueError(f"Duplicate JSON key: {k!r}")
        nk = k.strip()
        if nk in norm_seen:
            raise ValueError(f"Whitespace-colliding JSON key: {k!r}")
        norm_seen.add(nk)
        obj[k] = v
    return obj


def _write_outputs(log_dir: Path, reward: int, report: dict) -> None:
    log_dir.mkdir(parents=True, exist_ok=True)
    (log_dir / "reward.txt").write_text(f"{reward}\n", encoding="utf-8")
    (log_dir / "report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=True) + "\n", encoding="utf-8"
    )


def _strict_finite_number(x: object) -> float | None:
    if type(x) is bool or not isinstance(x, (int, float)):
        return None
    try:
        fx = float(x)
    except OverflowError:
        return None
    if not math.isfinite(fx):
        return None
    return fx


def main() -> None:
    if len(sys.argv) != 3:
        sys.exit("Usage: evaluate.py <answer_path> <log_dir>")

    ans_path = Path(sys.argv[1])
    log_dir = Path(sys.argv[2])
    gt = json.loads((Path(__file__).resolve().parent / "gt.json").read_text(encoding="utf-8"))

    if not ans_path.exists() or ans_path.is_dir():
        _write_outputs(log_dir, 0, {"reward": 0, "error": "answer.json missing"})
        return

    try:
        raw = ans_path.read_text(encoding="utf-8")
    except Exception as exc:
        _write_outputs(log_dir, 0, {"reward": 0, "error": f"unreadable file: {type(exc).__name__}"})
        return

    if not raw.strip():
        _write_outputs(log_dir, 0, {"reward": 0, "error": "answer.json empty"})
        return

    try:
        data = json.loads(
            raw,
            parse_constant=_reject_constant,
            object_pairs_hook=_strict_object_pairs_hook,
        )
    except Exception as exc:
        _write_outputs(log_dir, 0, {"reward": 0, "error": f"invalid JSON: {exc}"})
        return

    if type(data) is not dict:
        _write_outputs(log_dir, 0, {"reward": 0, "error": "root must be a JSON object"})
        return

    if set(data.keys()) != set(TOP_KEYS):
        _write_outputs(
            log_dir,
            0,
            {"reward": 0, "error": f"expected top-level keys {list(TOP_KEYS)}, got {sorted(data.keys())}"},
        )
        return

    errors: list[str] = []
    panel_summary: dict[str, dict] = {}
    total_ok = 0
    total_frags = 0

    for pname in TOP_KEYS:
        gt_panel = gt[pname]
        total_frags += len(gt_panel)
        pred_panel = data[pname]
        if type(pred_panel) is not dict or set(pred_panel.keys()) != set(gt_panel.keys()):
            errors.append(f"{pname} must be an object with exact fragment keys {sorted(gt_panel.keys())}")
            panel_summary[pname] = {"passed": 0, "total": len(gt_panel), "details": {}}
            continue

        p_ok = 0
        details: dict[str, dict] = {}
        for fid in sorted(gt_panel.keys()):
            pose = pred_panel[fid]
            if type(pose) is not dict or set(pose.keys()) != set(POSE_KEYS):
                errors.append(f"{pname}.{fid} must be an object with keys {list(POSE_KEYS)}")
                details[fid] = {"passed": False, "error": "invalid pose object"}
                continue
            ang = _strict_finite_number(pose["angle_deg"])
            dx = _strict_finite_number(pose["dx"])
            dy = _strict_finite_number(pose["dy"])
            if ang is None or dx is None or dy is None:
                errors.append(f"{pname}.{fid} pose values must be finite numbers (not bool/NaN/Inf)")
                details[fid] = {"passed": False, "error": "non-numeric pose value"}
                continue
            if not (0.0 <= ang < 360.0) or abs(dx) > MAX_ABS_COORD or abs(dy) > MAX_ABS_COORD:
                errors.append(f"{pname}.{fid} out of range (require 0 <= angle_deg < 360, |dx|,|dy| <= 1e6)")
                details[fid] = {"passed": False, "error": "pose out of range"}
                continue

            g = gt_panel[fid]
            ang_err = abs((ang - g["angle_deg"] + 180.0) % 360.0 - 180.0)
            pos_err = math.hypot(dx - g["dx"], dy - g["dy"])
            ok = (ang_err <= ANGLE_TOL_DEG) and (pos_err <= POS_TOL_PX)
            if ok:
                p_ok += 1
                total_ok += 1
            details[fid] = {
                "passed": ok,
                "angle_err_deg": round(ang_err, 2),
                "pos_err_px": round(pos_err, 2),
            }
        panel_summary[pname] = {"passed": p_ok, "total": len(gt_panel), "details": details}

    reward = 1 if (not errors and total_ok == total_frags) else 0
    report = {
        "reward": reward,
        "schema_valid": len(errors) == 0,
        "errors": errors,
        "total_passed": total_ok,
        "total_fragments": total_frags,
        "panels": panel_summary,
    }
    _write_outputs(log_dir, reward, report)


if __name__ == "__main__":
    main()
