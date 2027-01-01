#!/usr/bin/env python3
"""Stdlib-only hardened verifier for trans-ship-wake-av-001 (8x8 audio-visual bijection)."""

from __future__ import annotations

import argparse
import json
import os
import stat
from pathlib import Path

MAX_PRED_BYTES = 1024 * 1024  # 1 MiB cap


def _sanitize_for_json(obj: object) -> object:
    """Recursively make arbitrary parsed values safe for strict UTF-8 JSON reporting."""
    if isinstance(obj, str):
        return obj.encode("utf-8", errors="replace").decode("utf-8")
    if isinstance(obj, bool) or obj is None:
        return obj
    if isinstance(obj, int):
        if obj.bit_length() > 100:
            return f"<int:{obj.bit_length()}bits>"
        return obj
    if isinstance(obj, float):
        return obj
    if isinstance(obj, dict):
        return {_sanitize_for_json(str(k)): _sanitize_for_json(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_sanitize_for_json(v) for v in obj]
    return str(obj)


def write_out(reward_path: Path, report_path: Path, reward: int, report: dict) -> None:
    reward_path.write_text(f"{1 if reward == 1 else 0}\n", encoding="utf-8")
    safe_report = _sanitize_for_json(report)
    report_path.write_text(
        json.dumps(safe_report, indent=2, ensure_ascii=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )


def _reject_constant(token: str) -> None:
    raise ValueError(f"non-standard JSON numeric constant forbidden: {token!r}")


def _strict_object_pairs_hook(pairs: list[tuple[str, object]]) -> dict[str, object]:
    out: dict[str, object] = {}
    seen_stripped: set[str] = set()
    for k, v in pairs:
        if k in out:
            raise ValueError(f"duplicate JSON key: {k!r}")
        ks = k.strip()
        if ks in seen_stripped:
            raise ValueError(f"whitespace-colliding JSON key: {k!r}")
        seen_stripped.add(ks)
        out[k] = v
    return out


def load_strict_pred(pred_path: Path) -> tuple[dict | None, str | None]:
    try:
        st = os.lstat(pred_path)
    except FileNotFoundError:
        return None, "missing answer.json"
    except OSError as exc:
        return None, f"cannot stat answer.json: {exc}"

    if stat.S_ISLNK(st.st_mode):
        return None, "answer.json must be a regular file, not a symlink"
    if not stat.S_ISREG(st.st_mode):
        return None, "answer.json must be a regular file"
    if st.st_size == 0:
        return None, "answer.json is empty"
    if st.st_size > MAX_PRED_BYTES:
        return None, f"answer.json exceeds {MAX_PRED_BYTES} byte limit"

    try:
        raw_bytes = pred_path.read_bytes()
    except OSError as exc:
        return None, f"cannot read answer.json: {exc}"

    if raw_bytes.startswith(b"\xef\xbb\xbf"):
        return None, "UTF-8 BOM is forbidden in answer.json"

    try:
        text = raw_bytes.decode("utf-8")
    except UnicodeDecodeError as exc:
        return None, f"answer.json is not valid UTF-8: {exc}"

    try:
        data = json.loads(
            text,
            object_pairs_hook=_strict_object_pairs_hook,
            parse_constant=_reject_constant,
        )
    except Exception as exc:
        return None, f"strict JSON parse failed: {exc}"

    if not isinstance(data, dict):
        return None, "JSON root must be an object"
    return data, None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", required=True)
    ap.add_argument("--pred", required=True)
    ap.add_argument("--reward", required=True)
    ap.add_argument("--report", required=True)
    args = ap.parse_args()

    gt_data = json.loads(Path(args.gt).read_text(encoding="utf-8"))
    gt_map: dict[str, str] = gt_data["mapping"]
    expected_videos = set(gt_map.keys())
    expected_audios = set(gt_map.values())
    n_total = len(expected_videos)

    reward_path = Path(args.reward)
    report_path = Path(args.report)

    pred_data, err = load_strict_pred(Path(args.pred))
    if err is not None or pred_data is None:
        write_out(reward_path, report_path, 0, {"pass": False, "error": err, "correct": 0, "total": n_total})
        return

    if set(pred_data.keys()) != {"mapping"}:
        write_out(
            reward_path,
            report_path,
            0,
            {
                "pass": False,
                "error": f"root object must have exact key 'mapping' (got {sorted(pred_data.keys())})",
                "correct": 0,
                "total": n_total,
            },
        )
        return

    pred_map = pred_data.get("mapping")
    if not isinstance(pred_map, dict):
        write_out(
            reward_path,
            report_path,
            0,
            {"pass": False, "error": "'mapping' must be a JSON object", "correct": 0, "total": n_total},
        )
        return

    if set(pred_map.keys()) != expected_videos:
        write_out(
            reward_path,
            report_path,
            0,
            {
                "pass": False,
                "error": "mapping keys must match exact set video_01..video_08",
                "missing_keys": sorted(expected_videos - set(pred_map.keys())),
                "extra_keys": sorted(set(pred_map.keys()) - expected_videos),
                "correct": 0,
                "total": n_total,
            },
        )
        return

    for k, v in pred_map.items():
        if not isinstance(v, str) or v not in expected_audios:
            write_out(
                reward_path,
                report_path,
                0,
                {
                    "pass": False,
                    "error": f"invalid audio label for {k}: must be exact string in audio_01..audio_08",
                    "correct": 0,
                    "total": n_total,
                },
            )
            return

    if len(set(pred_map.values())) != n_total:
        write_out(
            reward_path,
            report_path,
            0,
            {
                "pass": False,
                "error": "mapping is not a 1-to-1 bijection (duplicate audio labels present)",
                "correct": 0,
                "total": n_total,
            },
        )
        return

    per_video = {}
    correct = 0
    for vk in sorted(expected_videos):
        ok = pred_map[vk] == gt_map[vk]
        if ok:
            correct += 1
        per_video[vk] = {"pred": pred_map[vk], "gt": gt_map[vk], "correct": ok}

    passed = correct == n_total
    write_out(
        reward_path,
        report_path,
        1 if passed else 0,
        {
            "pass": passed,
            "correct": correct,
            "total": n_total,
            "pair_accuracy": round(correct / n_total, 4),
            "per_video": per_video,
        },
    )


if __name__ == "__main__":
    main()
