#!/usr/bin/env python3
"""Offline deterministic binary {0, 1} verifier for ind-humanoid-handeye-001."""
import argparse
import json
import stat
from pathlib import Path

EXPECTED_HEADS = {f"head_{i:02d}" for i in range(1, 17)}
EXPECTED_WRISTS = {f"wrist_{i:02d}" for i in range(1, 17)}


def _reject_constant(token: str):
    raise ValueError(f"Non-standard JSON constant not allowed: {token}")


def _strict_object_pairs_hook(pairs):
    data = {}
    stripped_seen = set()
    for key, value in pairs:
        if not isinstance(key, str):
            raise ValueError("JSON object key must be a string")
        if key in data:
            raise ValueError(f"Duplicate JSON key: {key!r}")
        stripped = key.strip()
        if stripped in stripped_seen:
            raise ValueError(f"Whitespace-colliding JSON key: {key!r}")
        stripped_seen.add(stripped)
        data[key] = value
    return data


def validate_payload(data):
    if not isinstance(data, dict) or set(data.keys()) != {"matches"}:
        raise ValueError("Top-level object must contain only the 'matches' key")
    matches = data["matches"]
    if not isinstance(matches, dict):
        raise ValueError("'matches' must be a JSON object")
    if set(matches.keys()) != EXPECTED_HEADS:
        raise ValueError("Keys of 'matches' must be exactly head_01 through head_16")
    values = []
    for h_key in sorted(EXPECTED_HEADS):
        val = matches[h_key]
        if type(val) is not str:
            raise ValueError(f"Value for {h_key} must be a string")
        values.append(val)
    if set(values) != EXPECTED_WRISTS or len(values) != len(EXPECTED_WRISTS):
        raise ValueError("Values of 'matches' must be a bijection onto wrist_01 through wrist_16")
    return matches


def judge(gt_data, pred_path: Path):
    truth = validate_payload(gt_data)
    report = {
        "task": "vle/ind-humanoid-handeye-001",
        "passed": False,
        "reward": 0,
        "valid_format": False,
        "error": None,
        "matched": 0,
        "total": len(EXPECTED_HEADS),
        "continuous_score": 0.0,
    }
    try:
        info = pred_path.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_size == 0 or info.st_size > 65536:
            raise ValueError("Expected a non-empty regular file up to 64 KiB")
        raw = pred_path.read_text(encoding="utf-8")
        submitted = json.loads(
            raw,
            object_pairs_hook=_strict_object_pairs_hook,
            parse_constant=_reject_constant,
        )
        pred = validate_payload(submitted)
    except (OSError, UnicodeDecodeError, ValueError, TypeError, RecursionError, OverflowError) as exc:
        report["error"] = str(exc)[:240]
        return report

    matched = sum(1 for k in EXPECTED_HEADS if pred[k] == truth[k])
    passed = matched == len(EXPECTED_HEADS)
    report.update(
        passed=passed,
        reward=int(passed),
        valid_format=True,
        matched=matched,
        continuous_score=matched / len(EXPECTED_HEADS),
    )
    return report


def main():
    parser = argparse.ArgumentParser()
    for arg in ("gt", "pred", "reward", "report"):
        parser.add_argument(f"--{arg}", type=Path, required=True)
    args = parser.parse_args()

    gt_data = json.loads(
        args.gt.read_text(encoding="utf-8"),
        object_pairs_hook=_strict_object_pairs_hook,
        parse_constant=_reject_constant,
    )
    report = judge(gt_data, args.pred)
    args.reward.parent.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    args.reward.write_text(f"{report['reward']}\n", encoding="utf-8")
    print(json.dumps(report, allow_nan=False))


if __name__ == "__main__":
    main()
