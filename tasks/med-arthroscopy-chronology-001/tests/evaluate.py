#!/usr/bin/env python3
"""Offline deterministic binary verifier for med-arthroscopy-chronology-001."""

from __future__ import annotations

import argparse
import json
import stat
from pathlib import Path

MAX_ANSWER_BYTES = 65536


def _reject_constant(token: str) -> None:
    raise ValueError(f"non-standard JSON numeric constant not allowed: {token}")


def _strict_object_pairs(pairs: list[tuple[str, object]]) -> dict[str, object]:
    out: dict[str, object] = {}
    stripped_seen: set[str] = set()
    for key, val in pairs:
        if key in out:
            raise ValueError(f"duplicate JSON object key: {key!r}")
        norm = key.strip()
        if norm in stripped_seen:
            raise ValueError(f"whitespace-colliding JSON object key: {key!r}")
        stripped_seen.add(norm)
        out[key] = val
    return out


def _has_surrogate(text: str) -> bool:
    return any(0xD800 <= ord(ch) <= 0xDFFF for ch in text)


def _check_no_surrogates(node: object) -> None:
    if isinstance(node, str):
        if _has_surrogate(node):
            raise ValueError("unpaired UTF-16 surrogate in JSON string")
    elif isinstance(node, dict):
        for k, v in node.items():
            _check_no_surrogates(k)
            _check_no_surrogates(v)
    elif isinstance(node, list):
        for item in node:
            _check_no_surrogates(item)


def _kendall_tau_and_inversions(gt_order: list[str], pred_order: list[str]) -> tuple[float, int]:
    rank = {cid: idx for idx, cid in enumerate(gt_order)}
    seq = [rank[cid] for cid in pred_order]
    n = len(seq)
    total_pairs = n * (n - 1) // 2
    inversions = 0
    for i in range(n):
        for j in range(i + 1, n):
            if seq[i] > seq[j]:
                inversions += 1
    concordant = total_pairs - inversions
    tau = (concordant - inversions) / total_pairs if total_pairs else 0.0
    return tau, inversions


def _load_and_validate_prediction(
    pred_path: Path,
    expected_cases: list[str],
    expected_clips: set[str],
) -> dict[str, list[str]]:
    try:
        st = pred_path.lstat()
    except OSError as exc:
        raise ValueError(f"prediction file missing or inaccessible: {exc}") from exc

    if not stat.S_ISREG(st.st_mode):
        raise ValueError("prediction path must be a regular file (symlinks and directories rejected)")
    if st.st_size == 0:
        raise ValueError("prediction file is empty")
    if st.st_size > MAX_ANSWER_BYTES:
        raise ValueError(f"prediction file exceeds {MAX_ANSWER_BYTES} bytes ({st.st_size} bytes)")

    try:
        raw = pred_path.read_bytes().decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError(f"prediction file is not valid UTF-8: {exc}") from exc

    try:
        obj = json.loads(
            raw,
            object_pairs_hook=_strict_object_pairs,
            parse_constant=_reject_constant,
        )
    except (json.JSONDecodeError, ValueError, RecursionError) as exc:
        raise ValueError(f"invalid JSON: {exc}") from exc

    _check_no_surrogates(obj)

    if not isinstance(obj, dict):
        raise TypeError("root JSON value must be an object")
    if set(obj.keys()) != {"cases"}:
        raise ValueError(f"root object must have exact key {{'cases'}}, got {sorted(obj.keys())}")

    cases = obj["cases"]
    if not isinstance(cases, dict):
        raise TypeError("'cases' must be a JSON object")
    expected_case_set = set(expected_cases)
    if set(cases.keys()) != expected_case_set:
        raise ValueError(
            f"'cases' must contain exact keys {sorted(expected_case_set)}, got {sorted(cases.keys())}"
        )

    validated: dict[str, list[str]] = {}
    n_clips = len(expected_clips)
    for cid in expected_cases:
        seq = cases[cid]
        if not isinstance(seq, list):
            raise TypeError(f"cases[{cid!r}] must be a list of {n_clips} clip IDs")
        if len(seq) != n_clips:
            raise ValueError(f"cases[{cid!r}] must have length {n_clips}, got {len(seq)}")
        for idx, item in enumerate(seq):
            if type(item) is not str:
                raise TypeError(f"cases[{cid!r}][{idx}] must be a string")
            if item != item.strip():
                raise ValueError(f"cases[{cid!r}][{idx}] contains surrounding whitespace: {item!r}")
        if set(seq) != expected_clips:
            raise ValueError(
                f"cases[{cid!r}] must be a bijection of {sorted(expected_clips)}, got {seq}"
            )
        validated[cid] = list(seq)

    return validated


def evaluate(gt_path: Path, pred_path: Path) -> dict[str, object]:
    gt = json.loads(gt_path.read_text(encoding="utf-8"))
    gt_cases: dict[str, list[str]] = gt["cases"]
    expected_cases = sorted(gt_cases.keys())
    expected_clips = set(gt["expected_clip_ids"])
    total_cases = len(expected_cases)
    total_positions = sum(len(gt_cases[c]) for c in expected_cases)

    report: dict[str, object] = {
        "task_id": gt.get("task_id", "med-arthroscopy-chronology-001"),
        "valid_format": False,
        "reward": 0,
        "passed": False,
        "exact_cases": 0,
        "total_cases": total_cases,
        "exact_positions": 0,
        "total_positions": total_positions,
        "position_accuracy": 0.0,
        "mean_kendall_tau": 0.0,
        "total_inversions": None,
        "per_case": {},
        "error": None,
    }

    try:
        preds = _load_and_validate_prediction(pred_path, expected_cases, expected_clips)
    except (OSError, ValueError, TypeError, RecursionError, OverflowError) as exc:
        report["error"] = str(exc)[:300]
        return report

    report["valid_format"] = True
    exact_cases = 0
    exact_positions = 0
    total_inversions = 0
    taus: list[float] = []
    per_case: dict[str, object] = {}

    for cid in expected_cases:
        gt_seq = gt_cases[cid]
        pr_seq = preds[cid]
        pos_hits = sum(1 for a, b in zip(gt_seq, pr_seq) if a == b)
        is_exact = pr_seq == gt_seq
        tau, inv = _kendall_tau_and_inversions(gt_seq, pr_seq)
        exact_cases += int(is_exact)
        exact_positions += pos_hits
        total_inversions += inv
        taus.append(tau)
        per_case[cid] = {
            "exact_match": is_exact,
            "exact_positions": pos_hits,
            "total_positions": len(gt_seq),
            "kendall_tau": round(tau, 6),
            "inversions": inv,
            "gt": gt_seq,
            "pred": pr_seq,
            "mismatched_indices": [i for i, (a, b) in enumerate(zip(gt_seq, pr_seq)) if a != b],
        }

    passed = exact_cases == total_cases
    report["exact_cases"] = exact_cases
    report["exact_positions"] = exact_positions
    report["position_accuracy"] = round(exact_positions / total_positions, 6) if total_positions else 0.0
    report["mean_kendall_tau"] = round(sum(taus) / len(taus), 6) if taus else 0.0
    report["total_inversions"] = total_inversions
    report["per_case"] = per_case
    report["passed"] = passed
    report["reward"] = 1 if passed else 0
    return report


def main() -> int:
    ap = argparse.ArgumentParser(description="Offline verifier for med-arthroscopy-chronology-001")
    ap.add_argument("--gt", type=Path, required=True)
    ap.add_argument("--pred", type=Path, required=True)
    ap.add_argument("--reward", type=Path, required=True)
    ap.add_argument("--report", type=Path, required=True)
    args = ap.parse_args()

    report = evaluate(args.gt, args.pred)
    args.reward.parent.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    reward_val = 1 if report.get("reward") == 1 else 0
    args.reward.write_text(f"{reward_val}\n", encoding="utf-8")
    args.report.write_text(json.dumps(report, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    print(
        f"[eval] valid={report['valid_format']} reward={report['reward']} "
        f"exact_cases={report['exact_cases']}/{report['total_cases']} "
        f"exact_positions={report['exact_positions']}/{report['total_positions']} "
        f"mean_tau={report['mean_kendall_tau']} error={report['error']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
