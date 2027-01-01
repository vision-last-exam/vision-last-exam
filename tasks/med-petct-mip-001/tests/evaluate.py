#!/usr/bin/env python3
"""Strict pure-stdlib verifier for `med-petct-mip-001`."""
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

    gt_preds: Dict[str, Dict[str, Any]] = gt_data["predictions"]
    valid_ct_ids = set(gt_data["valid_ct_ids"])
    expected_pets = set(gt_preds.keys())
    ang_tol = float(gt_data["azimuth_tolerance_deg"])

    try:
        sub = parse_strict_json(answer_path)
    except Exception as exc:
        return fail(reward_path, report_path, str(exc))

    if not isinstance(sub, dict):
        return fail(reward_path, report_path, "Root JSON value must be an object")
    if set(sub.keys()) != {"predictions"}:
        return fail(
            reward_path,
            report_path,
            f"Root object must have sole key 'predictions', got {sorted(sub.keys())}",
        )

    preds = sub["predictions"]
    if not isinstance(preds, dict):
        return fail(reward_path, report_path, "'predictions' must be a JSON object")

    if set(preds.keys()) != expected_pets:
        missing = sorted(expected_pets - set(preds.keys()))
        extra = sorted(set(preds.keys()) - expected_pets)
        return fail(
            reward_path,
            report_path,
            f"Key mismatch in 'predictions' (missing={missing[:5]}, extra={extra[:5]})",
        )

    seen_ct: set[str] = set()
    id_correct = 0
    az_only_correct = 0
    joint_correct = 0
    max_ang_err_matched = 0.0
    ang_errs_all: List[float] = []
    per_pet: Dict[str, Dict[str, Any]] = {}

    for pid in sorted(expected_pets):
        entry = preds[pid]
        if not isinstance(entry, dict):
            return fail(reward_path, report_path, f"Entry for {pid} must be a JSON object")
        expected_fields = {"ct_id", "azimuth_deg"}
        if set(entry.keys()) != expected_fields:
            return fail(
                reward_path,
                report_path,
                f"Entry for {pid} must have exact keys {sorted(expected_fields)}, got {sorted(entry.keys())}",
            )

        ct_id = entry["ct_id"]
        az_raw = entry["azimuth_deg"]

        if not isinstance(ct_id, str) or ct_id not in valid_ct_ids:
            return fail(reward_path, report_path, f"Invalid ct_id for {pid}: {ct_id!r}")
        if ct_id in seen_ct:
            return fail(reward_path, report_path, f"Duplicate ct_id assignment: {ct_id!r}")
        seen_ct.add(ct_id)

        az = as_finite_float(az_raw)
        if az is None:
            return fail(reward_path, report_path, f"azimuth_deg for {pid} must be a finite JSON number")
        if not (0.0 <= az < 360.0):
            return fail(reward_path, report_path, f"azimuth_deg for {pid} out of range [0, 360)")

        gt_e = gt_preds[pid]
        id_ok = ct_id == gt_e["ct_id"]
        ang_err = circ_ang_diff(az, float(gt_e["azimuth_deg"]))
        az_ok = ang_err <= ang_tol
        full_ok = id_ok and az_ok
        ang_errs_all.append(ang_err)

        if id_ok:
            id_correct += 1
        if az_ok:
            az_only_correct += 1
        if full_ok:
            joint_correct += 1
            if ang_err > max_ang_err_matched:
                max_ang_err_matched = ang_err

        per_pet[pid] = {
            "id_ok": id_ok,
            "azimuth_ok": az_ok,
            "joint_ok": full_ok,
            "ang_err_deg": round(ang_err, 3),
        }

    if seen_ct != valid_ct_ids:
        return fail(reward_path, report_path, "Assignments do not form a bijection over all CT sheets")

    mean_ang_err = sum(ang_errs_all) / len(ang_errs_all) if ang_errs_all else 0.0
    reward = 1 if joint_correct == len(expected_pets) else 0
    report = {
        "reward": reward,
        "valid": True,
        "total": len(expected_pets),
        "id_correct": id_correct,
        "azimuth_only_correct": az_only_correct,
        "joint_correct": joint_correct,
        "mean_ang_err_deg": round(mean_ang_err, 3),
        "max_ang_err_deg_matched": round(max_ang_err_matched, 3),
        "per_pet": per_pet,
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
