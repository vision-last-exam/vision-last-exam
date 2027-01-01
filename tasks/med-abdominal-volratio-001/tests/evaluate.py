#!/usr/bin/env python3
"""Offline deterministic binary {0, 1} verifier for med-abdominal-volratio-001."""
import argparse
import json
import stat
from pathlib import Path

EXPECTED_CASES = [f"case_{i:02d}" for i in range(1, 17)]
EXPECTED_SET = set(EXPECTED_CASES)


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
    if not isinstance(data, dict) or set(data.keys()) != {"ranked_cases"}:
        raise ValueError("Top-level object must contain only the 'ranked_cases' key")
    arr = data["ranked_cases"]
    if not isinstance(arr, list) or len(arr) != len(EXPECTED_CASES):
        raise ValueError("Field 'ranked_cases' must be a list of exactly 16 case IDs")
    if any(type(x) is not str for x in arr) or set(arr) != EXPECTED_SET:
        raise ValueError("Field 'ranked_cases' must be a permutation of case_01 through case_16")
    return arr


def kendall_tau(pred, truth):
    pos = {c: i for i, c in enumerate(truth)}
    ranks = [pos[c] for c in pred]
    conc, disc = 0, 0
    n = len(ranks)
    for i in range(n):
        for j in range(i + 1, n):
            if ranks[i] < ranks[j]:
                conc += 1
            else:
                disc += 1
    return (conc - disc) / (n * (n - 1) / 2.0)


def judge(gt_data, pred_path: Path):
    truth = validate_payload(gt_data)
    report = {
        "task": "vle/med-abdominal-volratio-001",
        "passed": False,
        "reward": 0,
        "valid_format": False,
        "error": None,
        "exact_position_matches": 0,
        "total": len(EXPECTED_CASES),
        "kendall_tau": 0.0,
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

    exact = sum(1 for a, b in zip(pred, truth) if a == b)
    tau = kendall_tau(pred, truth)
    passed = pred == truth
    report.update(
        passed=passed,
        reward=int(passed),
        valid_format=True,
        exact_position_matches=exact,
        kendall_tau=round(tau, 4),
        continuous_score=round(0.5 * (tau + 1.0), 4),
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
