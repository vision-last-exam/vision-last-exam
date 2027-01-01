#!/usr/bin/env python3
"""Strict deterministic verifier for geo-hydro-acoustics-av-001."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

MAX_ANSWER_BYTES = 1024 * 1024  # 1 MiB safety cap


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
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


def _reject_constant(val: str) -> Any:
    raise ValueError(f"non-standard JSON constant not allowed: {val!r}")


def _write_result(reward_path: Path, report_path: Path, reward: int, report: dict[str, Any]) -> None:
    reward_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    reward_path.write_text(f"{1 if reward == 1 else 0}\n", encoding="utf-8")
    # ensure_ascii=True prevents UnicodeEncodeError if untrusted strings contain unpaired surrogates.
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")


def evaluate(gt_path: Path, pred_path: Path) -> tuple[int, dict[str, Any]]:
    gt_obj = json.loads(gt_path.read_text(encoding="utf-8"))
    gt_map: dict[str, str] = gt_obj["mapping"]
    expected_videos = set(gt_map.keys())
    expected_audios = set(gt_map.values())

    if pred_path.is_symlink() or not pred_path.is_file():
        return 0, {"reward": 0, "error": "missing or non-regular answer.json"}

    try:
        size = pred_path.stat().st_size
    except OSError as exc:
        return 0, {"reward": 0, "error": f"stat failed: {exc}"}

    if size == 0:
        return 0, {"reward": 0, "error": "empty answer.json"}
    if size > MAX_ANSWER_BYTES:
        return 0, {"reward": 0, "error": f"answer.json exceeds {MAX_ANSWER_BYTES} bytes ({size})"}

    try:
        raw_text = pred_path.read_text(encoding="utf-8")
    except Exception as exc:
        return 0, {"reward": 0, "error": f"invalid utf-8: {exc}"}

    try:
        pred_obj = json.loads(
            raw_text,
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=_reject_constant,
        )
    except Exception as exc:
        return 0, {"reward": 0, "error": f"invalid strict json: {exc}"}

    if not isinstance(pred_obj, dict):
        return 0, {"reward": 0, "error": "root JSON value must be an object"}

    if set(pred_obj.keys()) != {"mapping"}:
        return 0, {
            "reward": 0,
            "error": "root JSON object must contain exactly one key: 'mapping'",
        }

    pmap = pred_obj["mapping"]
    if not isinstance(pmap, dict):
        return 0, {"reward": 0, "error": "'mapping' must be a JSON object"}

    if set(pmap.keys()) != expected_videos:
        return 0, {
            "reward": 0,
            "error": "mapping keys must match exact video_01.mp4 .. video_08.mp4 filenames",
            "expected_keys": sorted(expected_videos),
            "got_keys": sorted(str(k) for k in pmap.keys()),
        }

    used_audios: set[str] = set()
    details: dict[str, dict[str, Any]] = {}
    n_correct = 0

    for vid in sorted(expected_videos):
        val = pmap[vid]
        if not isinstance(val, str):
            return 0, {
                "reward": 0,
                "error": f"mapping value for {vid!r} must be a string",
            }
        if val not in expected_audios:
            return 0, {
                "reward": 0,
                "error": f"mapping value for {vid!r} is not a valid audio filename",
            }
        used_audios.add(val)
        ok = val == gt_map[vid]
        if ok:
            n_correct += 1
        details[vid] = {"expected": gt_map[vid], "got": val, "ok": ok}

    is_bijection = len(used_audios) == len(expected_audios)
    if not is_bijection:
        return 0, {
            "reward": 0,
            "error": "mapping is not a valid 1-to-1 bijection (duplicate audio values)",
            "n_correct": n_correct,
            "n_total": len(expected_videos),
            "is_bijection": False,
            "details": details,
        }

    reward = 1 if n_correct == len(expected_videos) else 0
    return reward, {
        "reward": reward,
        "n_correct": n_correct,
        "n_total": len(expected_videos),
        "pair_accuracy": round(n_correct / len(expected_videos), 4),
        "is_bijection": True,
        "details": details,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Evaluate geo-hydro-acoustics-av-001 predictions.")
    ap.add_argument("--gt", required=True)
    ap.add_argument("--pred", required=True)
    ap.add_argument("--reward", required=True)
    ap.add_argument("--report", required=True)
    args = ap.parse_args()

    reward_path = Path(args.reward)
    report_path = Path(args.report)
    try:
        reward, report = evaluate(Path(args.gt), Path(args.pred))
    except Exception as exc:
        reward = 0
        report = {"reward": 0, "error": f"unhandled evaluation error: {exc}"}

    _write_result(reward_path, report_path, reward, report)
    print(f"n_correct={report.get('n_correct', 0)}/{report.get('n_total', 8)} reward={reward}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
