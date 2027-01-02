#!/usr/bin/env python3
"""Hardened binary {0, 1} verifier for art-irr-underdrawing-001."""
from __future__ import annotations

import argparse
import json
import math
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

MAX_ANSWER_BYTES = 1_048_576
MAX_ABS_DECIMAL = Decimal("1e9")
POS_TOL_SQ = Decimal("100")       # (10.0 px)^2 exact
ANG_TOL_DEG = Decimal("4.0")      # 4.0 deg exact
SCALE_TOL = Decimal("0.08")       # 0.08 exact
DEG_360 = Decimal("360")
DEG_180 = Decimal("180")
DEG_ZERO = Decimal("0")
REQUIRED_ENTRY_KEYS = frozenset({"panel", "center_x", "center_y", "rotation_deg", "scale", "mirrored"})


class StrictJsonError(ValueError):
    """Raised on malformed, non-standard, or duplicate/colliding-key JSON."""


def _reject_constant(token: str) -> Any:
    raise StrictJsonError(f"Non-standard JSON constant not allowed: {token!r}")


def _strict_pairs_hook(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    seen_stripped: dict[str, str] = {}
    for k, v in pairs:
        if k in out:
            raise StrictJsonError(f"Duplicate JSON key: {k!r}")
        ks = k.strip()
        if ks in seen_stripped:
            raise StrictJsonError(f"Whitespace-colliding JSON keys: {seen_stripped[ks]!r} vs {k!r}")
        seen_stripped[ks] = k
        out[k] = v
    return out


def _parse_decimal_token(raw: str) -> Decimal:
    if len(raw) > 64:
        raise StrictJsonError("Numeric token exceeds safe length")
    try:
        val = Decimal(raw)
    except InvalidOperation as exc:
        raise StrictJsonError(f"Invalid numeric token: {raw!r}") from exc
    if not val.is_finite():
        raise StrictJsonError(f"Non-finite numeric value: {raw!r}")
    if abs(val) > MAX_ABS_DECIMAL:
        raise StrictJsonError(f"Numeric value out of safe bounds: {raw!r}")
    return val


def load_strict_json(path: Path) -> Any:
    if not path.is_file():
        raise StrictJsonError(f"Answer file not found: {path}")
    size = path.stat().st_size
    if size == 0:
        raise StrictJsonError("Answer file is empty")
    if size > MAX_ANSWER_BYTES:
        raise StrictJsonError(f"Answer file exceeds {MAX_ANSWER_BYTES} bytes ({size} bytes)")
    raw_bytes = path.read_bytes()
    try:
        text = raw_bytes.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise StrictJsonError(f"Answer file is not valid UTF-8: {exc}") from exc
    try:
        return json.loads(
            text,
            object_pairs_hook=_strict_pairs_hook,
            parse_constant=_reject_constant,
            parse_float=_parse_decimal_token,
            parse_int=_parse_decimal_token,
        )
    except StrictJsonError:
        raise
    except Exception as exc:
        raise StrictJsonError(f"JSON parse error: {exc}") from exc


def _as_decimal(val: Any, field: str) -> Decimal:
    if isinstance(val, bool) or not isinstance(val, Decimal):
        raise StrictJsonError(f"Field {field!r} must be a finite JSON number")
    if not val.is_finite() or abs(val) > MAX_ABS_DECIMAL:
        raise StrictJsonError(f"Field {field!r} out of finite bounds")
    return val


def _circular_ang_diff_deg(a: Decimal, b: Decimal) -> Decimal:
    # Exact modular difference in [0, 180] using Decimal (Python Decimal % keeps dividend sign)
    diff = (a - b) % DEG_360
    if diff < DEG_ZERO:
        diff += DEG_360
    alt = DEG_360 - diff
    return diff if diff <= alt else alt


def evaluate(gt_path: Path, pred_path: Path) -> dict[str, Any]:
    gt_doc = load_strict_json(gt_path)
    gt_queries: dict[str, dict[str, Any]] = gt_doc["queries"]

    try:
        pred_doc = load_strict_json(pred_path)
    except StrictJsonError as exc:
        return {"reward": 0, "valid_format": False, "error": str(exc)}

    if not isinstance(pred_doc, dict) or set(pred_doc.keys()) != {"queries"}:
        return {"reward": 0, "valid_format": False, "error": "Top-level JSON must be an object with exact key 'queries'"}

    pq = pred_doc["queries"]
    if not isinstance(pq, dict):
        return {"reward": 0, "valid_format": False, "error": "'queries' must be a JSON object"}

    expected_keys = set(gt_queries.keys())
    actual_keys = set(pq.keys())
    if actual_keys != expected_keys:
        missing = sorted(expected_keys - actual_keys)
        extra = sorted(actual_keys - expected_keys)
        return {
            "reward": 0,
            "valid_format": False,
            "error": f"Query key mismatch (missing={missing[:5]}, extra={extra[:5]})",
        }

    checks: dict[str, dict[str, Any]] = {}
    passed = 0
    panel_ok_n = 0

    for qname in sorted(expected_keys):
        entry = pq[qname]
        g = gt_queries[qname]
        if not isinstance(entry, dict) or set(entry.keys()) != REQUIRED_ENTRY_KEYS:
            return {
                "reward": 0,
                "valid_format": False,
                "error": f"{qname} must be an object with exact keys {sorted(REQUIRED_ENTRY_KEYS)}",
            }

        panel = entry["panel"]
        mir = entry["mirrored"]
        if not isinstance(panel, str):
            return {"reward": 0, "valid_format": False, "error": f"{qname}.panel must be a string"}
        if not isinstance(mir, bool):
            return {"reward": 0, "valid_format": False, "error": f"{qname}.mirrored must be a boolean"}

        try:
            cx = _as_decimal(entry["center_x"], f"{qname}.center_x")
            cy = _as_decimal(entry["center_y"], f"{qname}.center_y")
            rot = _as_decimal(entry["rotation_deg"], f"{qname}.rotation_deg")
            sc = _as_decimal(entry["scale"], f"{qname}.scale")
        except StrictJsonError as exc:
            return {"reward": 0, "valid_format": False, "error": str(exc)}

        if rot < DEG_ZERO or rot >= DEG_360:
            return {
                "reward": 0,
                "valid_format": False,
                "error": f"{qname}.rotation_deg must be in [0, 360)",
            }
        if sc <= DEG_ZERO:
            return {
                "reward": 0,
                "valid_format": False,
                "error": f"{qname}.scale must be positive",
            }

        dx = cx - g["center_x"]
        dy = cy - g["center_y"]
        d_xy_sq = dx * dx + dy * dy
        d_ang = _circular_ang_diff_deg(rot, g["rotation_deg"])
        d_sc = abs(sc - g["scale"])

        p_ok = panel == g["panel"]
        m_ok = mir == g["mirrored"]
        xy_ok = d_xy_sq <= POS_TOL_SQ
        ang_ok = d_ang <= ANG_TOL_DEG
        sc_ok = d_sc <= SCALE_TOL
        ok = p_ok and m_ok and xy_ok and ang_ok and sc_ok

        panel_ok_n += int(p_ok)
        passed += int(ok)
        checks[qname] = {
            "panel_ok": p_ok,
            "mir_ok": m_ok,
            "d_xy": round(math.sqrt(float(d_xy_sq)), 4),
            "d_ang": round(float(d_ang), 4),
            "d_sc": round(float(d_sc), 6),
            "pass": ok,
        }

    reward = 1 if passed == len(expected_keys) else 0
    return {
        "reward": reward,
        "valid_format": True,
        "error": None,
        "panel_ok": f"{panel_ok_n}/{len(expected_keys)}",
        "passed": f"{passed}/{len(expected_keys)}",
        "checks": checks,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Evaluate art-irr-underdrawing-001 predictions.")
    ap.add_argument("--gt", type=Path, default=Path("/tests/gt.json"))
    ap.add_argument("--pred", type=Path, default=Path("/workspace/answer.json"))
    ap.add_argument("--reward", type=Path, default=Path("/logs/verifier/reward.txt"))
    ap.add_argument("--report", type=Path, default=Path("/logs/verifier/report.json"))
    args = ap.parse_args()

    result = evaluate(args.gt, args.pred)
    args.reward.parent.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.reward.write_text(f"{result['reward']}\n", encoding="utf-8")
    args.report.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    summary = {k: v for k, v in result.items() if k != "checks"}
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
