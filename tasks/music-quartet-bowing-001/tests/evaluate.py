#!/usr/bin/env python3
"""Offline binary {0, 1} verifier for music-quartet-bowing-001."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

EXPECTED_VIDEOS = [f"video_{i:02d}.mp4" for i in range(1, 9)]
EXPECTED_AUDIOS = [f"audio_{chr(ord('A') + i)}.wav" for i in range(24)]
EXPECTED_VIDEO_SET = set(EXPECTED_VIDEOS)
EXPECTED_AUDIO_SET = set(EXPECTED_AUDIOS)
MAX_ANSWER_BYTES = 1_048_576


def _reject_constant(token: str) -> Any:
    raise ValueError(f"Non-standard JSON constant rejected: {token}")


def _strict_object_pairs_hook(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    obj: dict[str, Any] = {}
    seen_stripped: set[str] = set()
    for key, val in pairs:
        if not isinstance(key, str):
            raise ValueError("JSON object key must be a string")
        if key in obj:
            raise ValueError(f"Duplicate JSON key: {key!r}")
        stripped = key.strip()
        if not stripped or stripped in seen_stripped:
            raise ValueError(f"Blank or whitespace-colliding JSON key: {key!r}")
        if key != stripped:
            raise ValueError(f"Leading/trailing whitespace in JSON key: {key!r}")
        seen_stripped.add(stripped)
        obj[key] = val
    return obj


def _sanitize_text(val: Any) -> str:
    text = str(val)
    return text.encode("utf-8", errors="replace").decode("utf-8")


def _write_outputs(log_dir: Path, reward: int, report: dict[str, Any]) -> None:
    log_dir.mkdir(parents=True, exist_ok=True)
    reward_val = 1 if reward == 1 else 0
    (log_dir / "reward.txt").write_text(f"{reward_val}\n", encoding="utf-8")
    (log_dir / "report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=True) + "\n",
        encoding="utf-8",
    )


def _load_gt(gt_path: Path) -> dict[str, str]:
    raw = gt_path.read_text(encoding="utf-8")
    data = json.loads(
        raw,
        parse_constant=_reject_constant,
        object_pairs_hook=_strict_object_pairs_hook,
    )
    if not isinstance(data, dict):
        raise ValueError("gt.json root must be an object")
    matches = data.get("matches")
    if not isinstance(matches, dict):
        raise ValueError("gt.json must contain a 'matches' object")
    if set(matches.keys()) != EXPECTED_VIDEO_SET:
        raise ValueError("gt.json matches keys do not match expected videos")
    vals = list(matches.values())
    if len(set(vals)) != len(vals) or not set(vals).issubset(EXPECTED_AUDIO_SET):
        raise ValueError("gt.json matches values must be unique valid audio names")
    return {k: str(v) for k, v in matches.items()}


def evaluate(workspace_dir: Path, gt_path: Path) -> tuple[int, dict[str, Any]]:
    gt_matches = _load_gt(gt_path)
    answer_path = workspace_dir / "answer.json"
    base_report: dict[str, Any] = {
        "task_id": "music-quartet-bowing-001",
        "reward": 0,
        "valid_submission": False,
        "correct_count": 0,
        "total_queries": len(EXPECTED_VIDEOS),
        "accuracy": 0.0,
        "error": None,
    }

    if not answer_path.is_file():
        base_report["error"] = "missing_answer_file"
        return 0, base_report

    try:
        size = answer_path.stat().st_size
    except OSError as exc:
        base_report["error"] = f"stat_error: {_sanitize_text(exc)}"
        return 0, base_report

    if size == 0:
        base_report["error"] = "empty_answer_file"
        return 0, base_report
    if size > MAX_ANSWER_BYTES:
        base_report["error"] = "answer_file_too_large"
        return 0, base_report

    try:
        raw_bytes = answer_path.read_bytes()
        raw_text = raw_bytes.decode("utf-8", errors="strict")
    except (OSError, UnicodeDecodeError) as exc:
        base_report["error"] = f"read_or_encoding_error: {_sanitize_text(exc)}"
        return 0, base_report

    if "\x00" in raw_text:
        base_report["error"] = "nul_byte_in_answer"
        return 0, base_report

    try:
        payload = json.loads(
            raw_text,
            parse_constant=_reject_constant,
            object_pairs_hook=_strict_object_pairs_hook,
        )
    except (json.JSONDecodeError, ValueError) as exc:
        base_report["error"] = f"invalid_json: {_sanitize_text(exc)}"
        return 0, base_report

    if not isinstance(payload, dict):
        base_report["error"] = "root_not_object"
        return 0, base_report

    if set(payload.keys()) != {"matches"}:
        base_report["error"] = "root_keys_must_be_exactly_matches"
        return 0, base_report

    matches = payload["matches"]
    if not isinstance(matches, dict):
        base_report["error"] = "matches_not_object"
        return 0, base_report

    if set(matches.keys()) != EXPECTED_VIDEO_SET:
        extra = sorted(set(matches.keys()) - EXPECTED_VIDEO_SET)
        missing = sorted(EXPECTED_VIDEO_SET - set(matches.keys()))
        base_report["error"] = (
            f"invalid_video_keys: missing={_sanitize_text(missing)} extra={_sanitize_text(extra)}"
        )
        return 0, base_report

    seen_audios: set[str] = set()
    for vid in EXPECTED_VIDEOS:
        val = matches[vid]
        if not isinstance(val, str):
            base_report["error"] = f"non_string_value_for_{vid}"
            return 0, base_report
        if val != val.strip():
            base_report["error"] = f"whitespace_padded_value_for_{vid}"
            return 0, base_report
        if val not in EXPECTED_AUDIO_SET:
            base_report["error"] = f"invalid_audio_label_for_{vid}: {_sanitize_text(val)}"
            return 0, base_report
        if val in seen_audios:
            base_report["error"] = f"duplicate_audio_assignment: {_sanitize_text(val)}"
            return 0, base_report
        seen_audios.add(val)

    per_item: dict[str, dict[str, Any]] = {}
    correct = 0
    for vid in EXPECTED_VIDEOS:
        pred = matches[vid]
        gold = gt_matches[vid]
        ok = pred == gold
        if ok:
            correct += 1
        per_item[vid] = {"predicted": pred, "correct": ok}

    reward = 1 if correct == len(EXPECTED_VIDEOS) else 0
    report = {
        "task_id": "music-quartet-bowing-001",
        "reward": reward,
        "valid_submission": True,
        "correct_count": correct,
        "total_queries": len(EXPECTED_VIDEOS),
        "accuracy": correct / len(EXPECTED_VIDEOS),
        "per_item": per_item,
        "error": None,
    }
    return reward, report


def main() -> int:
    workspace_dir = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
    log_dir = Path(os.environ.get("VLE_LOG_DIR", "/logs/verifier"))
    gt_path = Path(__file__).resolve().parent / "gt.json"
    try:
        reward, report = evaluate(workspace_dir, gt_path)
    except Exception as exc:
        reward = 0
        report = {
            "task_id": "music-quartet-bowing-001",
            "reward": 0,
            "valid_submission": False,
            "correct_count": 0,
            "total_queries": len(EXPECTED_VIDEOS),
            "accuracy": 0.0,
            "error": f"verifier_internal_error: {_sanitize_text(exc)}",
        }
    _write_outputs(log_dir, reward, report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
