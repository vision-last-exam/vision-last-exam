#!/usr/bin/env python3
"""Strict pure-stdlib verifier for `geo-lidar-canopy-001`."""
from __future__ import annotations

import json
import math
import os
import pathlib
import stat
import sys
from typing import Any, Dict, List, Tuple

MAX_FILE_BYTES = 1024 * 1024  # 1 MiB
if hasattr(sys, "set_int_max_str_digits"):
    sys.set_int_max_str_digits(4300)


def write_outputs(
    reward_path: pathlib.Path,
    report_path: pathlib.Path,
    reward: int,
    report: Dict[str, Any],
) -> None:
    reward_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    reward_path.write_text(f"{reward}\n", encoding="utf-8")
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


def fail(
    reward_path: pathlib.Path,
    report_path: pathlib.Path,
    msg: str,
    extra: Dict[str, Any] | None = None,
) -> int:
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

    for ch in text:
        if 0xD800 <= ord(ch) <= 0xDFFF:
            raise ValueError("Unpaired UTF-16 surrogate in input")

    data = json.loads(
        text,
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


def as_finite_float(val: Any) -> float | None:
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        return None
    try:
        f = float(val)
    except OverflowError:
        return None
    if not math.isfinite(f):
        return None
    return f


def circ_ang_diff(a: float, b: float) -> float:
    d = abs(a - b) % 360.0
    return min(d, 360.0 - d)


def evaluate(
    answer_path: pathlib.Path,
    gt_path: pathlib.Path,
    reward_path: pathlib.Path,
    report_path: pathlib.Path,
) -> int:
    try:
        gt_data = json.loads(gt_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return fail(reward_path, report_path, f"Internal GT load error: {exc}")

    gt_align: Dict[str, Dict[str, Any]] = gt_data["alignments"]
    valid_opt_ids = set(gt_data["valid_optical_ids"])
    expected_lidars = set(gt_align.keys())
    opt_size = float(gt_data["optical_size_px"])
    pos_tol = float(gt_data["pos_tolerance_px"])
    ang_tol = float(gt_data["angle_tolerance_deg"])

    try:
        sub = parse_strict_json(answer_path)
    except Exception as exc:
        return fail(reward_path, report_path, str(exc))

    if not isinstance(sub, dict):
        return fail(reward_path, report_path, "Root JSON value must be an object")
    if set(sub.keys()) != {"alignments"}:
        return fail(
            reward_path,
            report_path,
            f"Root object must have sole key 'alignments', got {sorted(sub.keys())}",
        )

    alignments = sub["alignments"]
    if not isinstance(alignments, dict):
        return fail(reward_path, report_path, "'alignments' must be a JSON object")

    if set(alignments.keys()) != expected_lidars:
        missing = sorted(expected_lidars - set(alignments.keys()))
        extra = sorted(set(alignments.keys()) - expected_lidars)
        return fail(
            reward_path,
            report_path,
            f"Key mismatch in 'alignments' (missing={missing[:5]}, extra={extra[:5]})",
        )

    seen_opt: set[str] = set()
    id_correct = 0
    pos_correct = 0
    flip_correct = 0
    angle_correct = 0
    joint_correct = 0
    max_pos_err = 0.0
    max_ang_err = 0.0
    per_lidar: Dict[str, Dict[str, Any]] = {}

    for lid in sorted(expected_lidars):
        entry = alignments[lid]
        if not isinstance(entry, dict):
            return fail(reward_path, report_path, f"Entry for {lid} must be a JSON object")
        expected_fields = {"optical_id", "center", "flip", "angle_deg"}
        if set(entry.keys()) != expected_fields:
            return fail(
                reward_path,
                report_path,
                f"Entry for {lid} must have exact keys {sorted(expected_fields)}, got {sorted(entry.keys())}",
            )

        opt_id = entry["optical_id"]
        center = entry["center"]
        flip = entry["flip"]
        ang_raw = entry["angle_deg"]

        if not isinstance(opt_id, str) or opt_id not in valid_opt_ids:
            return fail(reward_path, report_path, f"Invalid optical_id for {lid}: {opt_id!r}")
        if opt_id in seen_opt:
            return fail(reward_path, report_path, f"Duplicate optical_id assignment: {opt_id!r}")
        seen_opt.add(opt_id)

        if not isinstance(center, list) or len(center) != 2:
            return fail(reward_path, report_path, f"center for {lid} must be a 2-element list [cx, cy]")
        cx = as_finite_float(center[0])
        cy = as_finite_float(center[1])
        if cx is None or cy is None:
            return fail(reward_path, report_path, f"center for {lid} must contain finite JSON numbers")
        if not (0.0 <= cx <= opt_size and 0.0 <= cy <= opt_size):
            return fail(
                reward_path,
                report_path,
                f"center for {lid} out of bounds [0, {opt_size}]",
            )

        if not isinstance(flip, bool):
            return fail(reward_path, report_path, f"flip for {lid} must be a strict JSON boolean")

        ang = as_finite_float(ang_raw)
        if ang is None:
            return fail(reward_path, report_path, f"angle_deg for {lid} must be a finite JSON number")
        if not (0.0 <= ang < 360.0):
            return fail(reward_path, report_path, f"angle_deg for {lid} out of range [0, 360)")

        gt_e = gt_align[lid]
        id_ok = opt_id == gt_e["optical_id"]
        fl_ok = flip == bool(gt_e["flip"])
        pos_err = math.hypot(cx - float(gt_e["center"][0]), cy - float(gt_e["center"][1]))
        ang_err = circ_ang_diff(ang, float(gt_e["angle_deg"]))
        p_ok = id_ok and (pos_err <= pos_tol)
        a_ok = id_ok and fl_ok and (ang_err <= ang_tol)
        full_ok = id_ok and fl_ok and (pos_err <= pos_tol) and (ang_err <= ang_tol)

        if id_ok:
            id_correct += 1
        if p_ok:
            pos_correct += 1
        if id_ok and fl_ok:
            flip_correct += 1
        if a_ok:
            angle_correct += 1
        if full_ok:
            joint_correct += 1
            if pos_err > max_pos_err:
                max_pos_err = pos_err
            if ang_err > max_ang_err:
                max_ang_err = ang_err

        per_lidar[lid] = {
            "id_ok": id_ok,
            "pos_ok": p_ok,
            "flip_ok": bool(id_ok and fl_ok),
            "angle_ok": a_ok,
            "joint_ok": full_ok,
            "pos_err_px": round(pos_err, 3) if id_ok else None,
            "ang_err_deg": round(ang_err, 3) if (id_ok and fl_ok) else None,
        }

    if seen_opt != valid_opt_ids:
        return fail(reward_path, report_path, "Assignments do not form a bijection over all optical discs")

    reward = 1 if joint_correct == len(expected_lidars) else 0
    report = {
        "reward": reward,
        "valid": True,
        "total": len(expected_lidars),
        "id_correct": id_correct,
        "id_and_pos_correct": pos_correct,
        "id_and_flip_correct": flip_correct,
        "id_flip_and_angle_correct": angle_correct,
        "joint_correct": joint_correct,
        "max_pos_err_px_matched": round(max_pos_err, 3),
        "max_ang_err_deg_matched": round(max_ang_err, 3),
        "per_lidar": per_lidar,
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
