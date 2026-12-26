#!/usr/bin/env python3
"""Deterministic verifier for phys-tuningfork-splash-001."""
import argparse
import json
import math
from pathlib import Path

EXPECTED = [4, 2, 6, 8, 1, 7, 5, 3]
VALID = set(range(1, 9))


def write_outputs(reward_path: str, report_path: str, reward: int, report: dict) -> None:
    Path(reward_path).write_text(f"{reward}\n", encoding="utf-8")
    Path(report_path).write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def kendall_fraction(pred: list[int]) -> float:
    pos = {value: idx for idx, value in enumerate(pred)}
    concordant = sum(
        1
        for i in range(8)
        for j in range(i + 1, 8)
        if pos[EXPECTED[i]] < pos[EXPECTED[j]]
    )
    return concordant / 28.0


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", required=True)
    ap.add_argument("--pred", required=True)
    ap.add_argument("--reward", required=True)
    ap.add_argument("--report", required=True)
    args = ap.parse_args()

    gt = json.loads(Path(args.gt).read_text(encoding="utf-8"))
    expected = gt["ascending_order"]
    pred_path = Path(args.pred)
    if not pred_path.exists():
        write_outputs(args.reward, args.report, 0, {"reward": 0, "error": "missing answer.json"})
        return

    try:
        payload = json.loads(pred_path.read_text(encoding="utf-8"))
        raw = payload["ascending_order"]
        if not isinstance(raw, list) or len(raw) != 8:
            raise ValueError("ascending_order must be a list of length 8")
        if any(isinstance(value, bool) or not isinstance(value, int) for value in raw):
            raise ValueError("all entries must be integers")
        pred = list(raw)
    except Exception as exc:
        write_outputs(args.reward, args.report, 0, {"reward": 0, "error": f"parse error: {exc}"})
        return

    valid_permutation = set(pred) == VALID and len(set(pred)) == 8
    reward = int(valid_permutation and pred == expected)
    continuous = kendall_fraction(pred) if valid_permutation else 0.0
    report = {
        "reward": reward,
        "continuous_kendall_fraction": round(continuous, 4),
        "valid_permutation": valid_permutation,
        "pred": pred,
        "expected": expected,
    }
    write_outputs(args.reward, args.report, reward, report)


if __name__ == "__main__":
    main()
