#!/usr/bin/env python3
"""Strict binary verifier for bio-fpm-pupil-001.

Reads /workspace/answer.json (or $VLE_WORKSPACE_DIR/answer.json) and compares
against tests/gt.json. Always exits 0 for invalid submissions with reward = 0.
Writes only reward.txt and report.json inside $VLE_LOG_DIR (default /logs/verifier).
"""

from __future__ import annotations

import json
import math
import os
from pathlib import Path
from typing import Any

MAX_ANSWER_BYTES = 1024 * 1024
MAX_ABS_INT = 10**18
BOUNDARY_EPS = 1e-9
NUM_MODES = 6
EXPECTED_ENTRY_KEYS = {"zernike_rad", "theta_deg"}


class StrictJSONError(ValueError):
    """Raised when answer.json violates strict JSON or schema constraints."""


def _parse_int_strict(raw: str) -> int:
    if len(raw.lstrip("+-")) > 20:
        raise StrictJSONError("Integer literal exceeds supported magnitude")
    val = int(raw)
    if abs(val) > MAX_ABS_INT:
        raise StrictJSONError("Integer literal exceeds supported magnitude")
    return val


def _reject_constant(tok: str) -> Any:
    raise StrictJSONError(f"Non-standard JSON constant not allowed: {tok}")


def _no_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    obj: dict[str, Any] = {}
    for key, value in pairs:
        if key in obj:
            raise StrictJSONError(f"Duplicate JSON key: {key!r}")
        obj[key] = value
    return obj


def _check_no_surrogates(value: Any) -> None:
    if isinstance(value, str):
        for ch in value:
            if 0xD800 <= ord(ch) <= 0xDFFF:
                raise StrictJSONError("Unpaired UTF-16 surrogate in JSON string")
    elif isinstance(value, list):
        for item in value:
            _check_no_surrogates(item)
    elif isinstance(value, dict):
        for k, v in value.items():
            _check_no_surrogates(k)
            _check_no_surrogates(v)


def _load_strict_json(path: Path) -> Any:
    if not path.is_file() or path.is_symlink():
        raise StrictJSONError("Missing or invalid answer.json file")
    size = path.stat().st_size
    if size == 0:
        raise StrictJSONError("answer.json is empty")
    if size > MAX_ANSWER_BYTES:
        raise StrictJSONError("answer.json exceeds 1 MiB limit")
    raw_bytes = path.read_bytes()
    try:
        text = raw_bytes.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise StrictJSONError(f"answer.json is not valid UTF-8: {exc}") from exc
    if text.startswith("\ufeff"):
        raise StrictJSONError("UTF-8 BOM not allowed")
    try:
        parsed = json.loads(
            text,
            parse_int=_parse_int_strict,
            parse_constant=_reject_constant,
            object_pairs_hook=_no_duplicate_keys,
        )
    except StrictJSONError:
        raise
    except (ValueError, RecursionError) as exc:
        raise StrictJSONError(f"Malformed JSON: {exc}") from exc
    _check_no_surrogates(parsed)
    return parsed


def _is_finite_real(val: Any) -> bool:
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        return False
    try:
        fval = float(val)
    except (OverflowError, ValueError):
        return False
    return math.isfinite(fval)


def evaluate(workspace_dir: Path, gt_path: Path, log_dir: Path) -> dict[str, Any]:
    gt_doc = json.loads(gt_path.read_text(encoding="utf-8"))
    tol_c = float(gt_doc["tolerance_rad"])
    tol_th = float(gt_doc["tolerance_theta_deg"])
    mode_names: list[str] = list(gt_doc["zernike_order"])
    gt_slides: dict[str, dict[str, Any]] = gt_doc["slides"]
    expected_ids = set(gt_slides.keys())

    answer_path = workspace_dir / "answer.json"
    report: dict[str, Any] = {
        "valid_submission": False,
        "reward": 0,
        "tolerance_rad": tol_c,
        "tolerance_theta_deg": tol_th,
        "passed_slides": 0,
        "total_slides": len(expected_ids),
        "passed_coefficients": 0,
        "total_coefficients": len(expected_ids) * NUM_MODES,
        "passed_thetas": 0,
        "max_abs_err_rad": None,
        "max_abs_err_theta_deg": None,
        "slides": {},
        "error": None,
    }

    try:
        pred = _load_strict_json(answer_path)
        if not isinstance(pred, dict) or set(pred.keys()) != {"slides"}:
            raise StrictJSONError("Root object must have exact key {'slides'}")
        pred_slides = pred["slides"]
        if not isinstance(pred_slides, dict) or set(pred_slides.keys()) != expected_ids:
            raise StrictJSONError("slides object keys must match exact slide IDs")

        clean_entries: dict[str, tuple[list[float], float]] = {}
        for sid in sorted(expected_ids):
            entry = pred_slides[sid]
            if not isinstance(entry, dict) or set(entry.keys()) != EXPECTED_ENTRY_KEYS:
                raise StrictJSONError(f"{sid}: entry must have exact keys {sorted(EXPECTED_ENTRY_KEYS)}")
            vec = entry["zernike_rad"]
            if not isinstance(vec, list) or len(vec) != NUM_MODES:
                raise StrictJSONError(f"{sid}: zernike_rad must be a list of length {NUM_MODES}")
            if not all(_is_finite_real(x) for x in vec):
                raise StrictJSONError(f"{sid}: all zernike_rad entries must be finite real numbers")
            th = entry["theta_deg"]
            if not _is_finite_real(th):
                raise StrictJSONError(f"{sid}: theta_deg must be a finite real number")
            clean_entries[sid] = ([float(x) for x in vec], float(th))

        report["valid_submission"] = True
        passed_slides = 0
        passed_coeffs = 0
        passed_thetas = 0
        overall_max_c = 0.0
        overall_max_th = 0.0

        for sid in sorted(expected_ids):
            gt_vec = [float(x) for x in gt_slides[sid]["zernike_rad"]]
            gt_th = float(gt_slides[sid]["theta_deg"])
            pr_vec, pr_th = clean_entries[sid]

            errs = [abs(pr_vec[i] - gt_vec[i]) for i in range(NUM_MODES)]
            flags = [errs[i] <= tol_c + BOUNDARY_EPS for i in range(NUM_MODES)]
            th_err = abs(pr_th - gt_th)
            th_ok = th_err <= tol_th + BOUNDARY_EPS
            slide_ok = all(flags) and th_ok

            if slide_ok:
                passed_slides += 1
            passed_coeffs += sum(1 for f in flags if f)
            if th_ok:
                passed_thetas += 1
            max_e = max(errs)
            overall_max_c = max(overall_max_c, max_e)
            overall_max_th = max(overall_max_th, th_err)

            report["slides"][sid] = {
                "passed": slide_ok,
                "max_abs_err_rad": round(max_e, 9),
                "theta_err_deg": round(th_err, 9),
                "theta_passed": th_ok,
                "mode_errors_rad": {mode_names[i]: round(errs[i], 9) for i in range(NUM_MODES)},
                "mode_passed": {mode_names[i]: flags[i] for i in range(NUM_MODES)},
            }

        report["passed_slides"] = passed_slides
        report["passed_coefficients"] = passed_coeffs
        report["passed_thetas"] = passed_thetas
        report["max_abs_err_rad"] = round(overall_max_c, 9)
        report["max_abs_err_theta_deg"] = round(overall_max_th, 9)
        report["reward"] = 1 if passed_slides == len(expected_ids) else 0
    except StrictJSONError as exc:
        report["error"] = str(exc)
        report["reward"] = 0
    except Exception as exc:  # defensive: verifier must never crash without reward.txt
        report["error"] = f"Unexpected verifier error: {exc}"
        report["reward"] = 0

    log_dir.mkdir(parents=True, exist_ok=True)
    (log_dir / "reward.txt").write_text(f"{report['reward']}\n", encoding="utf-8")
    (log_dir / "report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=True) + "\n",
        encoding="utf-8",
    )
    return report


def main() -> None:
    workspace_dir = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
    log_dir = Path(os.environ.get("VLE_LOG_DIR", "/logs/verifier"))
    gt_path = Path(__file__).resolve().parent / "gt.json"
    evaluate(workspace_dir, gt_path, log_dir)


if __name__ == "__main__":
    main()
