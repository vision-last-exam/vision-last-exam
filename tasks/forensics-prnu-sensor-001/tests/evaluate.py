#!/usr/bin/env python3
"""Strict binary {0, 1} verifier for forensics-prnu-sensor-001."""

from __future__ import annotations

import argparse
import json
import math
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

MAX_ANSWER_BYTES = 1_000_000
VALID_CAMERAS = {"CAM_01", "CAM_02", "CAM_03", "CAM_04"}
EXPECTED_EVIDENCE_IDS = [f"E{i:02d}" for i in range(1, 13)]
REQUIRED_ENTRY_KEYS = {"camera_id", "mirrored", "angle_deg", "scale", "center_xy"}

CENTER_TOL_PX = Decimal("2.5")
CENTER_TOL_SQ = CENTER_TOL_PX * CENTER_TOL_PX  # exact 6.25
ANGLE_TOL_DEG = Decimal("0.6")
SCALE_TOL = Decimal("0.01")
DEC_ZERO = Decimal("0")
DEC_360 = Decimal("360")
DEC_180 = Decimal("180")
DEC_640 = Decimal("640")
DEC_MAX_ABS = Decimal("1e100")


def _strict_object_pairs_hook(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    seen_stripped: set[str] = set()
    for k, v in pairs:
        if k in out:
            raise ValueError(f"Duplicate JSON key: {k!r}")
        sk = k.strip()
        if sk in seen_stripped:
            raise ValueError(f"Whitespace-colliding JSON key: {k!r}")
        seen_stripped.add(sk)
        out[k] = v
    return out


def _reject_nonstandard_constant(token: str) -> Any:
    raise ValueError(f"Invalid JSON numeric constant: {token!r}")


def _parse_decimal_token(token: str) -> Decimal:
    try:
        d = Decimal(token)
    except InvalidOperation as exc:
        raise ValueError(f"Invalid numeric literal: {token!r}") from exc
    if not d.is_finite():
        raise ValueError(f"Non-finite numeric literal: {token!r}")
    if abs(d) > DEC_MAX_ABS:
        raise ValueError(f"Numeric literal out of safe range: {token[:32]!r}")
    return d


def _parse_finite_decimal(val: Any, name: str) -> Decimal:
    if isinstance(val, bool) or not isinstance(val, (Decimal, int, float)):
        raise ValueError(f"{name} must be a finite number, got {type(val).__name__}")
    if isinstance(val, Decimal):
        d = val
    elif isinstance(val, int):
        d = Decimal(val)
    else:
        if not math.isfinite(val):
            raise ValueError(f"{name} must be finite, got {val!r}")
        d = Decimal(str(val))
    if not d.is_finite() or abs(d) > DEC_MAX_ABS:
        raise ValueError(f"{name} out of finite range")
    return d


def _circular_angle_diff_deg(a: Decimal, b: Decimal) -> Decimal:
    diff = abs(a - b) % DEC_360
    if diff > DEC_180:
        diff = DEC_360 - diff
    return diff


def load_strict_json(path: Path) -> Any:
    if not path.is_file():
        raise FileNotFoundError(f"Missing answer file: {path}")
    size = path.stat().st_size
    if size > MAX_ANSWER_BYTES:
        raise ValueError(f"Answer file too large ({size} bytes > {MAX_ANSWER_BYTES})")
    raw = path.read_text(encoding="utf-8")
    return json.loads(
        raw,
        object_pairs_hook=_strict_object_pairs_hook,
        parse_constant=_reject_nonstandard_constant,
        parse_float=_parse_decimal_token,
        parse_int=_parse_decimal_token,
    )


def evaluate(answer_path: Path, gt_path: Path) -> dict[str, Any]:
    gt_root = json.loads(
        gt_path.read_text(encoding="utf-8"),
        parse_float=Decimal,
        parse_int=Decimal,
    )
    gt_ev = gt_root["evidence"]

    try:
        pred_root = load_strict_json(answer_path)
    except Exception as exc:
        return {
            "reward": 0,
            "valid_format": False,
            "error": str(exc),
            "passed": 0,
            "total": len(EXPECTED_EVIDENCE_IDS),
            "per_evidence": {},
        }

    if not isinstance(pred_root, dict) or set(pred_root.keys()) != {"evidence"}:
        return {
            "reward": 0,
            "valid_format": False,
            "error": "Top-level JSON must be an object with exact key 'evidence'",
            "passed": 0,
            "total": len(EXPECTED_EVIDENCE_IDS),
            "per_evidence": {},
        }

    pred_ev = pred_root["evidence"]
    if not isinstance(pred_ev, dict) or set(pred_ev.keys()) != set(EXPECTED_EVIDENCE_IDS):
        return {
            "reward": 0,
            "valid_format": False,
            "error": f"'evidence' must be an object with exact keys {EXPECTED_EVIDENCE_IDS}",
            "passed": 0,
            "total": len(EXPECTED_EVIDENCE_IDS),
            "per_evidence": {},
        }

    per_evidence: dict[str, Any] = {}
    passed = 0

    for eid in EXPECTED_EVIDENCE_IDS:
        entry = pred_ev[eid]
        if not isinstance(entry, dict) or set(entry.keys()) != REQUIRED_ENTRY_KEYS:
            return {
                "reward": 0,
                "valid_format": False,
                "error": f"{eid} must be an object with exact keys {sorted(REQUIRED_ENTRY_KEYS)}",
                "passed": 0,
                "total": len(EXPECTED_EVIDENCE_IDS),
                "per_evidence": {},
            }

        cam = entry["camera_id"]
        if not isinstance(cam, str) or cam not in VALID_CAMERAS:
            return {
                "reward": 0,
                "valid_format": False,
                "error": f"{eid}.camera_id must be one of {sorted(VALID_CAMERAS)}",
                "passed": 0,
                "total": len(EXPECTED_EVIDENCE_IDS),
                "per_evidence": {},
            }

        mir = entry["mirrored"]
        if not isinstance(mir, bool):
            return {
                "reward": 0,
                "valid_format": False,
                "error": f"{eid}.mirrored must be a boolean",
                "passed": 0,
                "total": len(EXPECTED_EVIDENCE_IDS),
                "per_evidence": {},
            }

        try:
            ang = _parse_finite_decimal(entry["angle_deg"], f"{eid}.angle_deg")
            sc = _parse_finite_decimal(entry["scale"], f"{eid}.scale")
        except ValueError as exc:
            return {
                "reward": 0,
                "valid_format": False,
                "error": str(exc),
                "passed": 0,
                "total": len(EXPECTED_EVIDENCE_IDS),
                "per_evidence": {},
            }

        if ang < DEC_ZERO or ang >= DEC_360:
            return {
                "reward": 0,
                "valid_format": False,
                "error": f"{eid}.angle_deg must lie in [0, 360), got {ang}",
                "passed": 0,
                "total": len(EXPECTED_EVIDENCE_IDS),
                "per_evidence": {},
            }

        if sc <= DEC_ZERO:
            return {
                "reward": 0,
                "valid_format": False,
                "error": f"{eid}.scale must be positive, got {sc}",
                "passed": 0,
                "total": len(EXPECTED_EVIDENCE_IDS),
                "per_evidence": {},
            }

        cxy = entry["center_xy"]
        if not isinstance(cxy, list) or len(cxy) != 2:
            return {
                "reward": 0,
                "valid_format": False,
                "error": f"{eid}.center_xy must be a 2-element list [cx, cy]",
                "passed": 0,
                "total": len(EXPECTED_EVIDENCE_IDS),
                "per_evidence": {},
            }

        try:
            cx = _parse_finite_decimal(cxy[0], f"{eid}.center_xy[0]")
            cy = _parse_finite_decimal(cxy[1], f"{eid}.center_xy[1]")
        except ValueError as exc:
            return {
                "reward": 0,
                "valid_format": False,
                "error": str(exc),
                "passed": 0,
                "total": len(EXPECTED_EVIDENCE_IDS),
                "per_evidence": {},
            }

        if not (DEC_ZERO <= cx < DEC_640 and DEC_ZERO <= cy < DEC_640):
            return {
                "reward": 0,
                "valid_format": False,
                "error": f"{eid}.center_xy must lie in [0, 640) x [0, 640), got {[float(cx), float(cy)]}",
                "passed": 0,
                "total": len(EXPECTED_EVIDENCE_IDS),
                "per_evidence": {},
            }

        gt = gt_ev[eid]
        cam_ok = cam == gt["camera_id"]
        mir_ok = mir == gt["mirrored"]
        dx = cx - gt["center_xy"][0]
        dy = cy - gt["center_xy"][1]
        center_err_sq = dx * dx + dy * dy
        angle_err = _circular_angle_diff_deg(ang, gt["angle_deg"])
        scale_err = abs(sc - gt["scale"])

        ok = (
            cam_ok
            and mir_ok
            and center_err_sq <= CENTER_TOL_SQ
            and angle_err <= ANGLE_TOL_DEG
            and scale_err <= SCALE_TOL
        )
        if ok:
            passed += 1
        per_evidence[eid] = {
            "pass": ok,
            "camera_ok": cam_ok,
            "mirrored_ok": mir_ok,
            "center_err_px": round(math.sqrt(float(center_err_sq)), 4),
            "angle_err_deg": round(float(angle_err), 4),
            "scale_err": round(float(scale_err), 7),
        }

    reward = 1 if passed == len(EXPECTED_EVIDENCE_IDS) else 0
    return {
        "reward": reward,
        "valid_format": True,
        "error": None,
        "passed": passed,
        "total": len(EXPECTED_EVIDENCE_IDS),
        "per_evidence": per_evidence,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--pred", "--answer", dest="pred", type=Path, default=Path("/workspace/answer.json"))
    ap.add_argument("--gt", type=Path, default=Path(__file__).resolve().parent / "gt.json")
    ap.add_argument("--report", "--out", dest="report", type=Path, default=None)
    ap.add_argument("--reward", type=Path, default=None)
    args = ap.parse_args()

    res = evaluate(args.pred, args.gt)
    if args.report is not None:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
    if args.reward is not None:
        args.reward.parent.mkdir(parents=True, exist_ok=True)
        args.reward.write_text(f"{res['reward']}\n", encoding="utf-8")
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
