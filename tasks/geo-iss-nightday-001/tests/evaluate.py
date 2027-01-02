#!/usr/bin/env python3
"""Strict pure-stdlib verifier for `geo-iss-nightday-001`."""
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

    gt_landmarks: Dict[str, Dict[str, List[float]]] = gt_data["landmarks"]
    max_lm_tol = float(gt_data["max_landmark_error_px"])
    max_mean_tol = float(gt_data["max_mean_error_px"])
    map_w = float(gt_data["day_map_width"])
    map_h = float(gt_data["day_map_height"])
    expected_scenes = set(gt_landmarks.keys())

    try:
        sub = parse_strict_json(answer_path)
    except Exception as exc:
        return fail(reward_path, report_path, str(exc))

    if not isinstance(sub, dict):
        return fail(reward_path, report_path, "Root JSON value must be an object")
    if set(sub.keys()) != {"landmarks"}:
        return fail(
            reward_path,
            report_path,
            f"Root object must have sole key 'landmarks', got {sorted(sub.keys())}",
        )

    landmarks = sub["landmarks"]
    if not isinstance(landmarks, dict):
        return fail(reward_path, report_path, "'landmarks' must be a JSON object")

    if set(landmarks.keys()) != expected_scenes:
        missing = sorted(expected_scenes - set(landmarks.keys()))
        extra = sorted(set(landmarks.keys()) - expected_scenes)
        return fail(
            reward_path,
            report_path,
            f"Scene key mismatch in 'landmarks' (missing={missing}, extra={extra})",
        )

    all_errs: List[float] = []
    within_tol = 0
    scene_pass = 0
    per_scene: Dict[str, Dict[str, Any]] = {}

    for sid in sorted(expected_scenes):
        sc_sub = landmarks[sid]
        sc_gt = gt_landmarks[sid]
        expected_pts = set(sc_gt.keys())

        if not isinstance(sc_sub, dict):
            return fail(reward_path, report_path, f"Entry for {sid} must be a JSON object")
        if set(sc_sub.keys()) != expected_pts:
            return fail(
                reward_path,
                report_path,
                f"Point keys for {sid} must be {sorted(expected_pts)}, got {sorted(sc_sub.keys())}",
            )

        sc_errs: List[float] = []
        sc_ok = 0
        per_pt: Dict[str, Dict[str, Any]] = {}

        for pid in sorted(expected_pts):
            raw_xy = sc_sub[pid]
            if not isinstance(raw_xy, list) or len(raw_xy) != 2:
                return fail(
                    reward_path,
                    report_path,
                    f"{sid}.{pid} must be a 2-element array [x, y]",
                )
            px = as_finite_float(raw_xy[0])
            py = as_finite_float(raw_xy[1])
            if px is None or py is None:
                return fail(
                    reward_path,
                    report_path,
                    f"{sid}.{pid} coordinates must be finite JSON numbers",
                )
            if not (0.0 <= px <= map_w and 0.0 <= py <= map_h):
                return fail(
                    reward_path,
                    report_path,
                    f"{sid}.{pid} coordinates out of image bounds [0, {map_w}] x [0, {map_h}]",
                )

            gx, gy = float(sc_gt[pid][0]), float(sc_gt[pid][1])
            err = math.hypot(px - gx, py - gy)
            ok = err <= max_lm_tol
            sc_errs.append(err)
            all_errs.append(err)
            if ok:
                sc_ok += 1
                within_tol += 1

            per_pt[pid] = {
                "ok": ok,
                "err_px": round(err, 3),
            }

        if sc_ok == len(expected_pts):
            scene_pass += 1
        per_scene[sid] = {
            "within_tol": sc_ok,
            "total": len(expected_pts),
            "mean_err_px": round(sum(sc_errs) / len(sc_errs), 3),
            "max_err_px": round(max(sc_errs), 3),
            "points": per_pt,
        }

    total_pts = len(all_errs)
    mean_err = sum(all_errs) / total_pts
    max_err = max(all_errs)
    reward = 1 if (within_tol == total_pts and mean_err <= max_mean_tol) else 0

    report = {
        "reward": reward,
        "valid": True,
        "total": total_pts,
        "within_tol": within_tol,
        "scene_pass": scene_pass,
        "mean_err_px": round(mean_err, 3),
        "max_err_px": round(max_err, 3),
        "per_scene": per_scene,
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
