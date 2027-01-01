#!/usr/bin/env python3
"""Strict pure-stdlib verifier for `med-mri-oblique-001`."""
from __future__ import annotations

import json
import os
import pathlib
import stat
import sys
from decimal import Decimal
from typing import Any, Dict, List, Tuple

MAX_FILE_BYTES = 1024 * 1024  # 1 MiB
ANGLE_TOL_DEG = Decimal("10.0")
DEG_360 = Decimal("360")
DEG_0 = Decimal("0")
VALID_QUADS = frozenset({"top_left", "top_right", "bottom_left", "bottom_right"})
REQUIRED_SCAN_FIELDS = frozenset({"patient_id", "anterior_angle_deg", "superior_quadrant"})


def write_outputs(reward_path: pathlib.Path, report_path: pathlib.Path, reward: int, report: Dict[str, Any]) -> None:
    reward_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    reward_path.write_text(f"{reward}\n", encoding="utf-8")
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


def fail(reward_path: pathlib.Path, report_path: pathlib.Path, msg: str, extra: Dict[str, Any] | None = None) -> int:
    rep: Dict[str, Any] = {"reward": 0, "valid": False, "error": msg}
    if extra:
        rep.update(extra)
    write_outputs(reward_path, report_path, 0, rep)
    return 0


def strict_object_pairs_hook(pairs: List[Tuple[str, Any]]) -> Dict[str, Any]:
    obj: Dict[str, Any] = {}
    seen_stripped: set[str] = set()
    for k, v in pairs:
        if k in obj:
            raise ValueError(f"Duplicate JSON key: {k!r}")
        ks = k.strip()
        if ks in seen_stripped:
            raise ValueError(f"Whitespace-colliding JSON key: {k!r}")
        seen_stripped.add(ks)
        obj[k] = v
    return obj


def reject_nonstandard_constant(val: str) -> Any:
    raise ValueError(f"Non-standard JSON constant not allowed: {val}")


def parse_strict_json(path: pathlib.Path) -> Any:
    if not path.exists() and not path.is_symlink():
        raise FileNotFoundError(f"Submission file not found: {path}")
    st = os.lstat(path)
    if stat.S_ISLNK(st.st_mode):
        raise ValueError("Submission path must not be a symlink")
    if not stat.S_ISREG(st.st_mode):
        raise ValueError("Submission path must be a regular file")
    if st.st_size == 0:
        raise ValueError("Submission file is empty")
    if st.st_size > MAX_FILE_BYTES:
        raise ValueError(f"Submission exceeds maximum size ({MAX_FILE_BYTES} bytes)")

    raw_bytes = path.read_bytes()
    try:
        text = raw_bytes.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise ValueError(f"Invalid UTF-8 encoding: {exc}") from exc

    # Reject raw JSON unicode surrogate escapes or lone surrogates
    for ch in text:
        if 0xD800 <= ord(ch) <= 0xDFFF:
            raise ValueError("Unpaired UTF-16 surrogate in input")

    data = json.loads(
        text,
        parse_float=Decimal,
        parse_int=Decimal,
        parse_constant=reject_nonstandard_constant,
        object_pairs_hook=strict_object_pairs_hook,
    )

    def check_surrogates(node: Any) -> None:
        if isinstance(node, str):
            for ch in node:
                if 0xD800 <= ord(ch) <= 0xDFFF:
                    raise ValueError("Unpaired UTF-16 surrogate in decoded JSON string")
        elif isinstance(node, dict):
            for k, v in node.items():
                check_surrogates(k)
                check_surrogates(v)
        elif isinstance(node, list):
            for item in node:
                check_surrogates(item)

    check_surrogates(data)
    return data


def circular_angle_diff(a: Decimal, b: Decimal) -> Decimal:
    diff = abs(a - b)
    return min(diff, DEG_360 - diff)


def evaluate(answer_path: pathlib.Path, gt_path: pathlib.Path, reward_path: pathlib.Path, report_path: pathlib.Path) -> int:
    try:
        gt_data = json.loads(gt_path.read_text(encoding="utf-8"), parse_float=Decimal, parse_int=Decimal)
    except Exception as exc:
        return fail(reward_path, report_path, f"Internal GT load error: {exc}")

    gt_scans: Dict[str, Dict[str, Any]] = gt_data["scans"]
    expected_scan_ids = set(gt_scans.keys())
    expected_patient_ids = {v["patient_id"] for v in gt_scans.values()}

    try:
        sub = parse_strict_json(answer_path)
    except Exception as exc:
        return fail(reward_path, report_path, str(exc))

    if not isinstance(sub, dict):
        return fail(reward_path, report_path, "Root JSON value must be an object")
    if set(sub.keys()) != {"scans"}:
        return fail(reward_path, report_path, f"Root object must have sole key 'scans', got {sorted(sub.keys())}")

    scans = sub["scans"]
    if not isinstance(scans, dict):
        return fail(reward_path, report_path, "'scans' must be a JSON object")
    if set(scans.keys()) != expected_scan_ids:
        missing = sorted(expected_scan_ids - set(scans.keys()))
        extra = sorted(set(scans.keys()) - expected_scan_ids)
        return fail(reward_path, report_path, f"Key mismatch in 'scans' (missing={missing[:5]}, extra={extra[:5]})")

    assigned_patients: set[str] = set()
    id_correct = 0
    angle_correct = 0
    quad_correct = 0
    full_correct = 0
    max_ang_err = Decimal("0")
    per_scan: Dict[str, Dict[str, Any]] = {}

    for sid in sorted(expected_scan_ids):
        entry = scans[sid]
        if not isinstance(entry, dict):
            return fail(reward_path, report_path, f"Entry for {sid} must be a JSON object")
        if set(entry.keys()) != REQUIRED_SCAN_FIELDS:
            return fail(reward_path, report_path, f"Entry for {sid} must have exact keys {sorted(REQUIRED_SCAN_FIELDS)}")

        pid = entry["patient_id"]
        if not isinstance(pid, str) or pid not in expected_patient_ids:
            return fail(reward_path, report_path, f"Invalid patient_id for {sid}: {pid!r}")
        if pid in assigned_patients:
            return fail(reward_path, report_path, f"Duplicate patient_id {pid!r} violates 1-to-1 bijection")
        assigned_patients.add(pid)

        ang = entry["anterior_angle_deg"]
        if isinstance(ang, bool) or not isinstance(ang, Decimal):
            return fail(reward_path, report_path, f"anterior_angle_deg for {sid} must be a JSON number")
        if not ang.is_finite():
            return fail(reward_path, report_path, f"anterior_angle_deg for {sid} must be finite")
        if ang < DEG_0 or ang >= DEG_360:
            return fail(reward_path, report_path, f"anterior_angle_deg for {sid} must lie in [0, 360), got {ang}")

        quad = entry["superior_quadrant"]
        if not isinstance(quad, str) or quad not in VALID_QUADS:
            return fail(reward_path, report_path, f"Invalid superior_quadrant for {sid}: {quad!r}")

        gt_entry = gt_scans[sid]
        ok_id = pid == gt_entry["patient_id"]
        ang_err = circular_angle_diff(ang, gt_entry["anterior_angle_deg"])
        ok_ang = ang_err <= ANGLE_TOL_DEG
        ok_quad = quad == gt_entry["superior_quadrant"]
        ok_all = ok_id and ok_ang and ok_quad

        if ok_id:
            id_correct += 1
        if ok_ang:
            angle_correct += 1
        if ok_quad:
            quad_correct += 1
        if ok_all:
            full_correct += 1
        if ang_err > max_ang_err:
            max_ang_err = ang_err

        per_scan[sid] = {
            "id_ok": ok_id,
            "angle_ok": ok_ang,
            "angle_err_deg": float(ang_err),
            "quad_ok": ok_quad,
            "all_ok": ok_all,
        }

    reward = 1 if full_correct == len(expected_scan_ids) else 0
    report = {
        "reward": reward,
        "valid": True,
        "total": len(expected_scan_ids),
        "id_correct": id_correct,
        "angle_correct": angle_correct,
        "quad_correct": quad_correct,
        "full_correct": full_correct,
        "max_angle_err_deg": float(max_ang_err),
        "per_scan": per_scan,
    }
    write_outputs(reward_path, report_path, reward, report)
    return 0


def main() -> int:
    if len(sys.argv) == 4:
        answer_path = pathlib.Path(sys.argv[1])
        reward_path = pathlib.Path(sys.argv[2])
        report_path = pathlib.Path(sys.argv[3])
    else:
        ws_dir = pathlib.Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
        log_dir = pathlib.Path(os.environ.get("VLE_LOG_DIR", "/logs/verifier"))
        answer_path = ws_dir / "answer.json"
        reward_path = log_dir / "reward.txt"
        report_path = log_dir / "report.json"
    gt_path = pathlib.Path(__file__).resolve().parent / "ground_truth.json"
    return evaluate(answer_path, gt_path, reward_path, report_path)


if __name__ == "__main__":
    raise SystemExit(main())
