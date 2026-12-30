#!/usr/bin/env python3
"""Strict pure-stdlib verifier for `art-origami-viewsync-001`."""
from __future__ import annotations

import json
import os
import pathlib
import stat
import sys
from typing import Any, Dict, List, Tuple

MAX_FILE_BYTES = 1024 * 1024  # 1 MiB
# Guard against extreme integer parsing DoS while allowing standard JSON ints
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


def is_strict_int(val: Any) -> bool:
    return isinstance(val, int) and not isinstance(val, bool)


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
    tol_frames = int(gt_data["tolerance_frames"])
    valid_heads = set(gt_data["valid_heads"])
    valid_wrists = set(gt_data["valid_wrists"])
    max_start_frame = int(gt_data["max_start_frame"])
    expected_wrists = set(gt_align.keys())
    expected_slots = {(h, w) for h in valid_heads for w in valid_wrists}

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

    if set(alignments.keys()) != expected_wrists:
        missing = sorted(expected_wrists - set(alignments.keys()))
        extra = sorted(set(alignments.keys()) - expected_wrists)
        return fail(
            reward_path,
            report_path,
            f"Key mismatch in 'alignments' (missing={missing[:5]}, extra={extra[:5]})",
        )

    seen_slots: set[Tuple[str, str]] = set()
    head_correct = 0
    wrist_correct = 0
    time_correct = 0
    joint_correct = 0
    max_abs_err = 0
    per_wrist: Dict[str, Dict[str, Any]] = {}

    for wid in sorted(expected_wrists):
        entry = alignments[wid]
        if not isinstance(entry, dict):
            return fail(reward_path, report_path, f"Entry for {wid} must be a JSON object")
        if set(entry.keys()) != {"head", "wrist", "start_frame"}:
            return fail(
                reward_path,
                report_path,
                f"Entry for {wid} must have exact keys ['head', 'start_frame', 'wrist'], got {sorted(entry.keys())}",
            )
        h_val = entry["head"]
        w_val = entry["wrist"]
        sf_val = entry["start_frame"]

        if not isinstance(h_val, str) or h_val not in valid_heads:
            return fail(reward_path, report_path, f"Invalid head for {wid}: {h_val!r}")
        if not isinstance(w_val, str) or w_val not in valid_wrists:
            return fail(reward_path, report_path, f"Invalid wrist side for {wid}: {w_val!r}")
        if not is_strict_int(sf_val):
            return fail(
                reward_path,
                report_path,
                f"start_frame for {wid} must be a strict JSON integer, got {type(sf_val).__name__}",
            )
        if sf_val < 0 or sf_val > max_start_frame:
            return fail(
                reward_path,
                report_path,
                f"start_frame for {wid} out of range [0, {max_start_frame}]",
            )

        slot = (h_val, w_val)
        if slot in seen_slots:
            return fail(
                reward_path,
                report_path,
                f"Duplicate (head, wrist) assignment: {slot!r}",
            )
        seen_slots.add(slot)

        gt_entry = gt_align[wid]
        h_ok = h_val == gt_entry["head"]
        w_ok = w_val == gt_entry["wrist"]
        err = abs(sf_val - int(gt_entry["start_frame"]))
        t_ok = err <= tol_frames
        ok = h_ok and w_ok and t_ok
        if h_ok:
            head_correct += 1
        if w_ok:
            wrist_correct += 1
        if h_ok and w_ok and t_ok:
            time_correct += 1
            joint_correct += 1
            if err > max_abs_err:
                max_abs_err = err
        per_wrist[wid] = {
            "head_ok": h_ok,
            "wrist_ok": w_ok,
            "time_ok": bool(h_ok and w_ok and t_ok),
            "joint_ok": ok,
            "abs_frame_err": err if (h_ok and w_ok) else None,
        }

    if seen_slots != expected_slots:
        return fail(reward_path, report_path, "Assignments do not form a bijection over all 12 (head, wrist) slots")

    reward = 1 if joint_correct == len(expected_wrists) else 0
    report = {
        "reward": reward,
        "valid": True,
        "total": len(expected_wrists),
        "head_correct": head_correct,
        "wrist_correct": wrist_correct,
        "joint_correct": joint_correct,
        "max_abs_frame_err_matched": max_abs_err,
        "per_wrist": per_wrist,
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
