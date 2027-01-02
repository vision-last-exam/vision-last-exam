#!/usr/bin/env python3
"""Strict stdlib-only verifier for ind-bimanual-wrist-exo-sync-001."""

from __future__ import annotations

import argparse
import json
import math
import re
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

MAX_ANSWER_BYTES = 1_048_576
MAX_NUM_TOKEN_LEN = 64
WRIST_KEYS = [f"wrist_{i:02d}" for i in range(1, 13)]
VALID_EXO_IDS = {f"exo_{chr(65 + j)}" for j in range(16)}
OFFSET_MIN = Decimal("0.0")
OFFSET_MAX = Decimal("6.6")
OFFSET_TOL = Decimal("0.28")

_NUM_TOKEN_RE = re.compile(r"(?<![A-Za-z0-9_\"\\])[-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?")


class SchemaValidationError(ValueError):
    """Raised when answer.json violates strict JSON or schema rules."""


def _contains_surrogate(text: str) -> bool:
    return any(0xD800 <= ord(ch) <= 0xDFFF for ch in text)


def _strict_pairs_hook(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    trimmed_seen: set[str] = set()
    for key, val in pairs:
        if not isinstance(key, str) or _contains_surrogate(key):
            raise SchemaValidationError("Invalid or surrogate JSON key")
        if key != key.strip():
            raise SchemaValidationError(f"Whitespace-padded JSON key rejected: {key!r}")
        if key in out or key.strip() in trimmed_seen:
            raise SchemaValidationError(f"Duplicate or colliding JSON key rejected: {key!r}")
        if isinstance(val, str) and _contains_surrogate(val):
            raise SchemaValidationError("Unpaired UTF-16 surrogate in string value")
        out[key] = val
        trimmed_seen.add(key.strip())
    return out


def _reject_nonfinite(constant: str) -> Any:
    raise SchemaValidationError(f"Non-finite JSON constant rejected: {constant}")


def _check_numeric_tokens(raw_text: str) -> None:
    # Reject giant integer / exponent bombs before json.loads / Decimal conversion
    for m in _NUM_TOKEN_RE.finditer(raw_text):
        tok = m.group(0)
        if len(tok) > MAX_NUM_TOKEN_LEN:
            raise SchemaValidationError("Oversized numeric token rejected")
        if "e" in tok or "E" in tok:
            parts = re.split(r"[eE]", tok, maxsplit=1)
            try:
                exp_val = int(parts[1])
            except ValueError as exc:
                raise SchemaValidationError("Malformed exponent") from exc
            if abs(exp_val) > 300:
                raise SchemaValidationError("Exponent out of safe range")


def _to_exact_decimal(val: Any) -> Decimal:
    if isinstance(val, Decimal):
        if not val.is_finite():
            raise SchemaValidationError("Non-finite Decimal")
        return val
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        raise SchemaValidationError(f"Expected JSON number (not bool/str), got {type(val).__name__}")
    if isinstance(val, float) and not math.isfinite(val):
        raise SchemaValidationError("Non-finite float value")
    s = repr(val) if isinstance(val, float) else str(val)
    if len(s) > MAX_NUM_TOKEN_LEN:
        raise SchemaValidationError("Numeric representation too long")
    try:
        d = Decimal(s)
    except InvalidOperation as exc:
        raise SchemaValidationError("Invalid Decimal value") from exc
    if not d.is_finite():
        raise SchemaValidationError("Non-finite Decimal")
    return d


def grade(answer_path: Path, gt_path: Path) -> tuple[int, dict[str, Any]]:
    gt = json.loads(gt_path.read_text(encoding="utf-8"))
    gt_map: dict[str, str] = gt["wrist_to_exo"]
    gt_off: dict[str, Decimal] = {k: Decimal(str(v)) for k, v in gt["exo_offset_sec"].items()}

    if not answer_path.exists() or not answer_path.is_file() or answer_path.is_symlink():
        return 0, {"status": "missing_or_not_regular_file", "reward": 0}

    size = answer_path.stat().st_size
    if size == 0 or size > MAX_ANSWER_BYTES:
        return 0, {"status": "invalid_file_size", "bytes": size, "reward": 0}

    try:
        raw_bytes = answer_path.read_bytes()
        raw_text = raw_bytes.decode("utf-8", errors="strict")
    except UnicodeDecodeError:
        return 0, {"status": "invalid_utf8", "reward": 0}

    if not raw_text.strip():
        return 0, {"status": "empty_or_whitespace", "reward": 0}

    try:
        _check_numeric_tokens(raw_text)
        data = json.loads(
            raw_text,
            object_pairs_hook=_strict_pairs_hook,
            parse_constant=_reject_nonfinite,
            parse_float=Decimal,
        )
    except (SchemaValidationError, json.JSONDecodeError, ValueError, RecursionError) as exc:
        return 0, {"status": "json_parse_or_key_error", "detail": str(exc)[:200], "reward": 0}

    if not isinstance(data, dict):
        return 0, {"status": "top_level_not_object", "reward": 0}

    if set(data.keys()) != {"wrist_to_exo", "exo_offset_sec"}:
        return 0, {"status": "invalid_top_level_keys", "reward": 0}

    pred_map = data["wrist_to_exo"]
    pred_off = data["exo_offset_sec"]
    if not isinstance(pred_map, dict) or not isinstance(pred_off, dict):
        return 0, {"status": "fields_not_objects", "reward": 0}

    expected_keys = set(WRIST_KEYS)
    if set(pred_map.keys()) != expected_keys or set(pred_off.keys()) != expected_keys:
        return 0, {"status": "invalid_wrist_keys", "reward": 0}

    seen_exos: set[str] = set()
    dec_offsets: dict[str, Decimal] = {}
    try:
        for k in WRIST_KEYS:
            ev = pred_map[k]
            if not isinstance(ev, str) or ev not in VALID_EXO_IDS:
                raise SchemaValidationError(f"Invalid exo ID for {k}: {ev!r}")
            if ev in seen_exos:
                raise SchemaValidationError(f"Non-injective duplicate exo ID: {ev!r}")
            seen_exos.add(ev)

            dv = _to_exact_decimal(pred_off[k])
            if dv < OFFSET_MIN or dv > OFFSET_MAX:
                raise SchemaValidationError(f"Offset out of [0.0, 6.6] for {k}: {dv}")
            dec_offsets[k] = dv
    except SchemaValidationError as exc:
        return 0, {"status": "schema_or_bijection_error", "detail": str(exc)[:200], "reward": 0}

    link_hits = 0
    offset_hits = 0
    joint_hits = 0
    per_item: dict[str, dict[str, Any]] = {}
    for k in WRIST_KEYS:
        l_ok = pred_map[k] == gt_map[k]
        err = abs(dec_offsets[k] - gt_off[k])
        o_ok = err <= OFFSET_TOL
        j_ok = l_ok and o_ok
        link_hits += int(l_ok)
        offset_hits += int(o_ok)
        joint_hits += int(j_ok)
        per_item[k] = {
            "link_ok": l_ok,
            "offset_ok": o_ok,
            "joint_ok": j_ok,
            "abs_offset_err_sec": float(err),
        }

    reward = 1 if joint_hits == len(WRIST_KEYS) else 0
    return reward, {
        "status": "scored",
        "reward": reward,
        "wrist_to_exo_hits": link_hits,
        "exo_offset_hits": offset_hits,
        "items_joint_passed": joint_hits,
        "total_items": len(WRIST_KEYS),
        "per_item": per_item,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--answer", required=True, type=Path)
    ap.add_argument("--gt", required=True, type=Path)
    ap.add_argument("--reward-out", required=True, type=Path)
    ap.add_argument("--report-out", required=True, type=Path)
    args = ap.parse_args()

    try:
        reward, report = grade(args.answer, args.gt)
    except Exception as exc:  # defensive fallback
        reward = 0
        report = {"status": "internal_grader_exception", "detail": str(exc)[:200], "reward": 0}

    args.reward_out.parent.mkdir(parents=True, exist_ok=True)
    args.report_out.parent.mkdir(parents=True, exist_ok=True)
    args.reward_out.write_text(f"{reward}\n", encoding="utf-8")
    args.report_out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
