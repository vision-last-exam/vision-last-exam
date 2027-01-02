#!/usr/bin/env python3
"""Strict pure-stdlib verifier for `ind-ebsd-graintrack-001`."""
from __future__ import annotations

import json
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

    gt_grains: Dict[str, Dict[str, Any]] = gt_data["grains"]
    valid_ebsd_ids = set(gt_data["valid_ebsd_ids"])
    valid_grain_ids = set(gt_data["valid_grain_ids"])
    expected_bses = set(gt_grains.keys())

    try:
        sub = parse_strict_json(answer_path)
    except Exception as exc:
        return fail(reward_path, report_path, str(exc))

    if not isinstance(sub, dict):
        return fail(reward_path, report_path, "Root JSON value must be an object")
    if set(sub.keys()) != {"grains"}:
        return fail(
            reward_path,
            report_path,
            f"Root object must have sole key 'grains', got {sorted(sub.keys())}",
        )

    grains = sub["grains"]
    if not isinstance(grains, dict):
        return fail(reward_path, report_path, "'grains' must be a JSON object")

    if set(grains.keys()) != expected_bses:
        missing = sorted(expected_bses - set(grains.keys()))
        extra = sorted(set(grains.keys()) - expected_bses)
        return fail(
            reward_path,
            report_path,
            f"Key mismatch in 'grains' (missing={missing[:5]}, extra={extra[:5]})",
        )

    seen_ebsd: set[str] = set()
    ebsd_correct = 0
    joint_correct = 0
    per_bse: Dict[str, Dict[str, Any]] = {}

    for bid in sorted(expected_bses):
        entry = grains[bid]
        if not isinstance(entry, dict):
            return fail(reward_path, report_path, f"Entry for {bid} must be a JSON object")
        expected_fields = {"ebsd_id", "grain_id"}
        if set(entry.keys()) != expected_fields:
            return fail(
                reward_path,
                report_path,
                f"Entry for {bid} must have exact keys {sorted(expected_fields)}, got {sorted(entry.keys())}",
            )

        ebsd_id = entry["ebsd_id"]
        grain_id = entry["grain_id"]

        if not isinstance(ebsd_id, str) or ebsd_id not in valid_ebsd_ids:
            return fail(reward_path, report_path, f"Invalid ebsd_id for {bid}: {ebsd_id!r}")
        if ebsd_id in seen_ebsd:
            return fail(reward_path, report_path, f"Duplicate ebsd_id assignment: {ebsd_id!r}")
        seen_ebsd.add(ebsd_id)

        if not isinstance(grain_id, str) or grain_id not in valid_grain_ids:
            return fail(reward_path, report_path, f"Invalid grain_id for {bid}: {grain_id!r}")

        gt_e = gt_grains[bid]
        eb_ok = ebsd_id == gt_e["ebsd_id"]
        gr_ok = eb_ok and (grain_id == gt_e["grain_id"])
        if eb_ok:
            ebsd_correct += 1
        if gr_ok:
            joint_correct += 1
        per_bse[bid] = {"ebsd_ok": eb_ok, "grain_ok": gr_ok}

    if seen_ebsd != valid_ebsd_ids:
        return fail(reward_path, report_path, "Assignments do not form a bijection over all EBSD maps")

    reward = 1 if joint_correct == len(expected_bses) else 0
    report = {
        "reward": reward,
        "valid": True,
        "total": len(expected_bses),
        "ebsd_correct": ebsd_correct,
        "joint_correct": joint_correct,
        "per_bse": per_bse,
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
