#!/usr/bin/env python3
"""Strict binary verifier for med-fibroid-motion-001."""
import argparse
import json
import sys
from pathlib import Path

EXPECTED_CLIPS = [f"clip_{i:02d}" for i in range(1, 11)]
VALID_CANDS = {f"cand_{chr(ord('A') + i)}" for i in range(16)}


def write_outputs(reward_path: Path, report_path: Path, reward: int, report: dict) -> None:
    reward_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    reward_path.write_text(f"{reward}\n", encoding="utf-8")
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", required=True)
    ap.add_argument("--pred", required=True)
    ap.add_argument("--reward", required=True)
    ap.add_argument("--report", required=True)
    args = ap.parse_args()

    gt_path = Path(args.gt)
    pred_path = Path(args.pred)
    reward_path = Path(args.reward)
    report_path = Path(args.report)

    gt = json.loads(gt_path.read_text(encoding="utf-8"))["matches"]

    if not pred_path.is_file():
        write_outputs(
            reward_path, report_path, 0,
            {"ok": False, "error": "missing answer.json", "correct": 0, "total": len(EXPECTED_CLIPS), "reward": 0},
        )
        return 0

    try:
        text = pred_path.read_bytes().decode("utf-8", errors="strict")
    except Exception as exc:
        write_outputs(
            reward_path, report_path, 0,
            {"ok": False, "error": f"invalid utf-8: {exc}", "correct": 0, "total": len(EXPECTED_CLIPS), "reward": 0},
        )
        return 0

    if not text.strip():
        write_outputs(
            reward_path, report_path, 0,
            {"ok": False, "error": "empty answer.json", "correct": 0, "total": len(EXPECTED_CLIPS), "reward": 0},
        )
        return 0

    def _no_dups(pairs):
        obj = {}
        for k, v in pairs:
            if k in obj:
                raise ValueError(f"duplicate JSON key: {k!r}")
            obj[k] = v
        return obj

    def _no_bad_const(val):
        raise ValueError(f"invalid JSON constant: {val!r}")

    try:
        raw = json.loads(text, object_pairs_hook=_no_dups, parse_constant=_no_bad_const)
    except Exception as exc:
        write_outputs(
            reward_path, report_path, 0,
            {"ok": False, "error": f"invalid json: {exc}", "correct": 0, "total": len(EXPECTED_CLIPS), "reward": 0},
        )
        return 0

    if not isinstance(raw, dict) or set(raw.keys()) != {"matches"}:
        write_outputs(
            reward_path, report_path, 0,
            {"ok": False, "error": "top-level object must contain only 'matches'", "correct": 0, "total": len(EXPECTED_CLIPS), "reward": 0},
        )
        return 0

    matches = raw["matches"]
    if not isinstance(matches, dict):
        write_outputs(
            reward_path, report_path, 0,
            {"ok": False, "error": "'matches' must be a JSON object", "correct": 0, "total": len(EXPECTED_CLIPS), "reward": 0},
        )
        return 0

    if set(matches.keys()) != set(EXPECTED_CLIPS):
        write_outputs(
            reward_path, report_path, 0,
            {"ok": False, "error": "keys must be exactly clip_01..clip_10", "correct": 0, "total": len(EXPECTED_CLIPS), "reward": 0},
        )
        return 0

    vals = []
    for k in EXPECTED_CLIPS:
        v = matches[k]
        if not isinstance(v, str) or v not in VALID_CANDS:
            write_outputs(
                reward_path, report_path, 0,
                {"ok": False, "error": f"invalid candidate id for {k}: {v!r}", "correct": 0, "total": len(EXPECTED_CLIPS), "reward": 0},
            )
            return 0
        vals.append(v)

    if len(set(vals)) != len(EXPECTED_CLIPS):
        write_outputs(
            reward_path, report_path, 0,
            {"ok": False, "error": "assigned candidate IDs must be strictly distinct (injective)", "correct": 0, "total": len(EXPECTED_CLIPS), "reward": 0},
        )
        return 0

    correct = sum(1 for k in EXPECTED_CLIPS if matches[k] == gt[k])
    reward = 1 if correct == len(EXPECTED_CLIPS) else 0
    write_outputs(
        reward_path,
        report_path,
        reward,
        {"ok": True, "correct": correct, "total": len(EXPECTED_CLIPS), "reward": reward},
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
