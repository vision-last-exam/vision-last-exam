#!/usr/bin/env python3
"""Strict deterministic offline verifier for phys-saturn-ringshadow-001."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

MAX_ANSWER_BYTES = 1 * 1024 * 1024
EXPECTED_KEY = "ordered_ids"


class StrictJSONError(ValueError):
    """Raised when submission JSON violates strict formatting or schema rules."""


def _unique_object_pairs_hook(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    seen_stripped: set[str] = set()
    for key, value in pairs:
        if key in out:
            raise StrictJSONError(f"duplicate JSON key: {key!r}")
        stripped = key.strip()
        if stripped in seen_stripped:
            raise StrictJSONError(f"whitespace-colliding JSON key: {key!r}")
        seen_stripped.add(stripped)
        out[key] = value
    return out


def _reject_non_standard_constant(token: str) -> Any:
    raise StrictJSONError(f"non-standard JSON numeric constant: {token!r}")


def _strict_loads(raw_text: str) -> Any:
    return json.loads(
        raw_text,
        object_pairs_hook=_unique_object_pairs_hook,
        parse_constant=_reject_non_standard_constant,
    )


def _kendall_tau_and_inversions(pred_ranks: list[int]) -> tuple[float, int]:
    n = len(pred_ranks)
    if n < 2:
        return 0.0, 0
    inversions = 0
    total_pairs = n * (n - 1) // 2
    for i in range(n):
        for j in range(i + 1, n):
            if pred_ranks[i] > pred_ranks[j]:
                inversions += 1
    concordant = total_pairs - inversions
    tau = (concordant - inversions) / total_pairs
    return round(tau, 6), inversions


def _spearman_rho(pred_ranks: list[int]) -> float:
    n = len(pred_ranks)
    if n < 2:
        return 0.0
    d2 = sum((pred_ranks[i] - i) ** 2 for i in range(n))
    rho = 1.0 - (6.0 * d2) / (n * (n * n - 1))
    return round(rho, 6)


def evaluate_submission(answer_path: Path, gt_path: Path) -> dict[str, Any]:
    gt_raw = gt_path.read_text(encoding="utf-8")
    gt_data = _strict_loads(gt_raw)
    if not isinstance(gt_data, dict) or EXPECTED_KEY not in gt_data:
        raise RuntimeError("Invalid ground-truth file structure.")
    gt_order = gt_data[EXPECTED_KEY]
    if not isinstance(gt_order, list) or not all(isinstance(x, str) for x in gt_order):
        raise RuntimeError("Invalid ground-truth ordered_ids list.")
    n_expected = len(gt_order)
    gt_set = set(gt_order)
    gt_rank = {obs_id: idx for idx, obs_id in enumerate(gt_order)}

    base_report: dict[str, Any] = {
        "reward": 0,
        "valid_submission": False,
        "exact_matches": 0,
        "total": n_expected,
        "kendall_tau": None,
        "spearman_rho": None,
        "inversions": None,
        "error": None,
    }

    if not answer_path.exists():
        base_report["error"] = "missing_answer_file"
        return base_report
    if answer_path.is_dir() or not answer_path.is_file():
        base_report["error"] = "answer_path_not_regular_file"
        return base_report

    try:
        size_bytes = answer_path.stat().st_size
    except OSError:
        base_report["error"] = "unreadable_answer_file"
        return base_report
    if size_bytes == 0:
        base_report["error"] = "empty_answer_file"
        return base_report
    if size_bytes > MAX_ANSWER_BYTES:
        base_report["error"] = "answer_file_too_large"
        return base_report

    try:
        raw_bytes = answer_path.read_bytes()
    except OSError:
        base_report["error"] = "unreadable_answer_file"
        return base_report
    if raw_bytes.startswith(b"\xef\xbb\xbf"):
        base_report["error"] = "unexpected_utf8_bom"
        return base_report
    try:
        raw_text = raw_bytes.decode("utf-8")
    except UnicodeDecodeError:
        base_report["error"] = "invalid_utf8"
        return base_report

    try:
        data = _strict_loads(raw_text)
    except (StrictJSONError, json.JSONDecodeError, ValueError) as exc:
        base_report["error"] = f"invalid_json: {exc}"
        return base_report

    if not isinstance(data, dict):
        base_report["error"] = "top_level_not_object"
        return base_report

    keys = set(data.keys())
    if keys != {EXPECTED_KEY}:
        missing = sorted({EXPECTED_KEY} - keys)
        extra = sorted(keys - {EXPECTED_KEY})
        base_report["error"] = f"invalid_top_level_keys: missing={missing}, extra={extra}"
        return base_report

    pred = data[EXPECTED_KEY]
    if not isinstance(pred, list):
        base_report["error"] = "ordered_ids_not_list"
        return base_report

    if len(pred) != n_expected:
        base_report["error"] = f"wrong_length: expected={n_expected}, got={len(pred)}"
        return base_report

    for idx, item in enumerate(pred):
        if type(item) is not str:
            base_report["error"] = f"non_string_element_at_index_{idx}"
            return base_report
        if item != item.strip():
            base_report["error"] = f"whitespace_padded_id_at_index_{idx}"
            return base_report

    pred_set = set(pred)
    if len(pred_set) != n_expected:
        base_report["error"] = "duplicate_ids_in_ordered_ids"
        return base_report
    if pred_set != gt_set:
        unknown = sorted(pred_set - gt_set)
        missing = sorted(gt_set - pred_set)
        base_report["error"] = f"id_set_mismatch: unknown={unknown}, missing={missing}"
        return base_report

    exact_matches = sum(1 for a, b in zip(pred, gt_order, strict=True) if a == b)
    pred_ranks = [gt_rank[obs_id] for obs_id in pred]
    tau, inversions = _kendall_tau_and_inversions(pred_ranks)
    rho = _spearman_rho(pred_ranks)
    reward = 1 if exact_matches == n_expected else 0

    return {
        "reward": reward,
        "valid_submission": True,
        "exact_matches": exact_matches,
        "total": n_expected,
        "kendall_tau": tau,
        "spearman_rho": rho,
        "inversions": inversions,
        "error": None,
    }


def _write_outputs(report: dict[str, Any], reward_path: Path, report_path: Path) -> None:
    reward_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    reward_val = 1 if report.get("reward") == 1 else 0
    reward_path.write_text(f"{reward_val}\n", encoding="utf-8")
    report_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify phys-saturn-ringshadow-001 submission.")
    parser.add_argument("--answer", required=True, type=Path)
    parser.add_argument("--gt", required=True, type=Path)
    parser.add_argument("--reward", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    args = parser.parse_args()

    try:
        report = evaluate_submission(args.answer, args.gt)
    except Exception as exc:  # pragma: no cover - defensive fallback
        report = {
            "reward": 0,
            "valid_submission": False,
            "exact_matches": 0,
            "total": 12,
            "kendall_tau": None,
            "spearman_rho": None,
            "inversions": None,
            "error": f"internal_verifier_error: {type(exc).__name__}",
        }
    _write_outputs(report, args.reward, args.report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
