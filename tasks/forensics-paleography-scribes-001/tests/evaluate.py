#!/usr/bin/env python3
"""Pure-stdlib strict partition verifier for forensics-paleography-scribes-001 (TASK_DESIGN.md §4.3)."""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

MAX_SUBMISSION_BYTES = 1_048_576


def fail(msg: str) -> tuple[int, dict]:
    return 0, {"reward": 0, "valid": False, "error": msg}


def strict_json_loads(raw: str) -> object:
    def reject_const(tok: str) -> None:
        raise ValueError(f"Non-standard JSON constant: {tok!r}")

    def check_pairs(pairs: list[tuple[str, object]]) -> dict[str, object]:
        out: dict[str, object] = {}
        seen_norm: set[str] = set()
        for k, v in pairs:
            if k in out:
                raise ValueError(f"Duplicate JSON key: {k!r}")
            kn = k.strip()
            if kn in seen_norm:
                raise ValueError(f"Whitespace-colliding JSON key: {k!r}")
            seen_norm.add(kn)
            out[k] = v
        return out

    return json.loads(raw, parse_constant=reject_const, object_pairs_hook=check_pairs)


def comb2(n: int) -> int:
    return n * (n - 1) // 2


def compute_partition_metrics(
    pred_groups: list[list[str]],
    gt_groups: list[list[str]],
    n_items: int,
) -> dict[str, object]:
    pred_part = {frozenset(g) for g in pred_groups}
    gt_part = {frozenset(g) for g in gt_groups}
    exact_groups_matched = len(pred_part & gt_part)

    gt_lbl = {fid: gi for gi, g in enumerate(gt_groups) for fid in g}
    pred_lbl = {fid: pi for pi, g in enumerate(pred_groups) for fid in g}

    cont: Counter[tuple[int, int]] = Counter()
    for fid in gt_lbl:
        cont[(gt_lbl[fid], pred_lbl[fid])] += 1

    sum_nij = sum(comb2(v) for v in cont.values())
    sum_ai = sum(comb2(len(g)) for g in gt_groups)
    sum_bj = sum(comb2(len(g)) for g in pred_groups)
    total_pairs = comb2(n_items)

    tp = sum_nij
    fp = sum_bj - sum_nij
    fn = sum_ai - sum_nij
    precision = tp / (tp + fp) if (tp + fp) > 0 else (1.0 if fn == 0 else 0.0)
    recall = tp / (tp + fn) if (tp + fn) > 0 else (1.0 if fp == 0 else 0.0)
    pair_f1 = (2.0 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0

    expected = (sum_ai * sum_bj) / total_pairs if total_pairs > 0 else 0.0
    max_idx = 0.5 * (sum_ai + sum_bj)
    denom = max_idx - expected
    ari = (sum_nij - expected) / denom if abs(denom) > 1e-12 else (1.0 if pred_part == gt_part else 0.0)

    size_pred = dict(sorted(Counter(len(g) for g in pred_groups).items()))
    size_gt = dict(sorted(Counter(len(g) for g in gt_groups).items()))

    return {
        "exact_groups_matched": exact_groups_matched,
        "total_gt_groups": len(gt_groups),
        "predicted_num_groups": len(pred_groups),
        "pairwise_tp": tp,
        "false_merges": fp,
        "false_splits": fn,
        "pairwise_precision": round(precision, 4),
        "pairwise_recall": round(recall, 4),
        "pairwise_f1": round(pair_f1, 4),
        "adjusted_rand_index": round(ari, 4),
        "size_distribution_pred": {str(k): v for k, v in size_pred.items()},
        "size_distribution_gt": {str(k): v for k, v in size_gt.items()},
    }


def grade(sub_path: Path, gt_path: Path) -> tuple[int, dict]:
    if sub_path.is_symlink():
        return fail("Submission file must not be a symlink")
    if not sub_path.is_file():
        return fail(f"Submission file not found: {sub_path}")
    if sub_path.stat().st_size > MAX_SUBMISSION_BYTES:
        return fail("Submission file exceeds 1 MiB limit")

    try:
        raw = sub_path.read_text(encoding="utf-8")
    except Exception as exc:
        return fail(f"UTF-8 read error: {exc}")

    try:
        sub = strict_json_loads(raw)
    except Exception as exc:
        return fail(f"Invalid JSON: {exc}")

    gt = json.loads(gt_path.read_text(encoding="utf-8"))
    gt_groups: list[list[str]] = gt["groups"]
    expected_folios = {fid for g in gt_groups for fid in g}

    if not isinstance(sub, dict) or set(sub.keys()) != {"groups"}:
        return fail("Top-level JSON must be an object with sole key 'groups'")

    sub_groups = sub["groups"]
    if not isinstance(sub_groups, list) or len(sub_groups) == 0:
        return fail("Key 'groups' must be a non-empty JSON array of folio-ID arrays")

    seen_folios: set[str] = set()
    for gi, grp in enumerate(sub_groups):
        if not isinstance(grp, list) or len(grp) == 0:
            return fail(f"Group {gi} must be a non-empty list of folio IDs")
        for item in grp:
            if not isinstance(item, str) or item not in expected_folios:
                return fail(f"Group {gi}: invalid folio_id {item!r}")
            if item in seen_folios:
                return fail(f"Duplicate folio_id {item!r}: partition violated")
            seen_folios.add(item)

    if seen_folios != expected_folios:
        missing = sorted(expected_folios - seen_folios)
        return fail(f"Incomplete partition: missing {len(missing)} folio(s), e.g. {missing[:5]}")

    pred_part = {frozenset(g) for g in sub_groups}
    gt_part = {frozenset(g) for g in gt_groups}
    reward = 1 if pred_part == gt_part else 0
    metrics = compute_partition_metrics(sub_groups, gt_groups, len(expected_folios))
    return reward, {"reward": reward, "valid": True, **metrics}


def main() -> None:
    if len(sys.argv) != 4:
        print("Usage: evaluate.py <answer.json> <reward.txt> <report.json>", file=sys.stderr)
        sys.exit(2)
    ans_p, rew_p, rep_p = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    gt_p = Path(__file__).resolve().parent / "ground_truth.json"
    rew_p.parent.mkdir(parents=True, exist_ok=True)
    rep_p.parent.mkdir(parents=True, exist_ok=True)
    try:
        reward, report = grade(ans_p, gt_p)
    except Exception as exc:
        reward, report = 0, {"reward": 0, "valid": False, "error": f"Unexpected verifier error: {exc}"}
    rew_p.write_text(f"{reward}\n", encoding="utf-8")
    rep_p.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    sys.exit(0)


if __name__ == "__main__":
    main()
