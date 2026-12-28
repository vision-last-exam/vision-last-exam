#!/usr/bin/env python3
"""Evaluator for geo-hydraulic-jump-001."""
import argparse
import json
import math
from decimal import Decimal
from pathlib import Path

import numpy as np
from scipy.stats import kendalltau


def finite_number(value):
    # JSON decimals are parsed as Decimal, integers as int. Exclude bool.
    try:
        return type(value) in (int, Decimal) and math.isfinite(float(value))
    except OverflowError:
        return False


def median_within_limit(estimates, references, field, threshold):
    # With seven clips the median is at most the limit iff at least four
    # values are in range. Compare to inclusive decimal bounds before rounding.
    limit = Decimal(str(threshold))
    hits = 0
    for k, row in references.items():
        ref = Decimal(str(row[field]))
        if ref * (1 - limit) <= estimates[k][field] <= ref * (1 + limit):
            hits += 1
    return hits > len(references) // 2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", required=True)
    ap.add_argument("--pred", required=True)
    ap.add_argument("--reward", required=True)
    ap.add_argument("--report", required=True)
    args = ap.parse_args()

    gt = json.loads(Path(args.gt).read_text())
    gt_order = [int(x) for x in gt["froude_ascending_order"]]
    gt_est = gt["estimates"]

    try:
        pred = json.loads(
            Path(args.pred).read_text(), parse_float=Decimal, object_pairs_hook=unique_object
        )
    except Exception as e:
        Path(args.reward).write_text("0\n")
        Path(args.report).write_text(json.dumps({"passed": False, "error": f"Invalid JSON: {e}"}, indent=2))
        return

    pred_order = pred.get("froude_ascending_order", []) if isinstance(pred, dict) else []
    pred_est = pred.get("estimates", {}) if isinstance(pred, dict) else {}

    valid_perm = (
        isinstance(pred_order, list)
        and len(pred_order) == len(gt_order)
        and all(type(x) is int for x in pred_order)
        and sorted(pred_order) == sorted(gt_order)
    )
    if valid_perm:
        gt_rank = [gt_order.index(i) for i in sorted(gt_order)]
        pr_rank = [pred_order.index(i) for i in sorted(gt_order)]
        tau = float(kendalltau(gt_rank, pr_rank).statistic)
    else:
        tau = -1.0

    fr_errs, ratio_errs = [], []
    valid_estimates = isinstance(pred_est, dict) and pred_est.keys() == gt_est.keys()
    per_clip = {}
    for k, gval in gt_est.items():
        pval = pred_est.get(k) if isinstance(pred_est, dict) else None
        if (isinstance(pval, dict) and pval.keys() == gval.keys()
                and all(finite_number(x) for x in pval.values())):
            p_fr = float(pval["froude_number"])
            p_r = float(pval["conjugate_depth_ratio"])
            e_fr = abs(p_fr - gval["froude_number"]) / gval["froude_number"]
            e_r = abs(p_r - gval["conjugate_depth_ratio"]) / gval["conjugate_depth_ratio"]
            fr_errs.append(e_fr)
            ratio_errs.append(e_r)
            per_clip[str(k)] = {"gt_fr1": gval["froude_number"], "pred_fr1": p_fr, "rel_err_fr1": round(e_fr, 4),
                                "gt_ratio": gval["conjugate_depth_ratio"], "pred_ratio": p_r, "rel_err_ratio": round(e_r, 4)}
        else:
            valid_estimates = False
            fr_errs.append(1.0)
            ratio_errs.append(1.0)
            per_clip[str(k)] = {"error": "missing_or_invalid"}

    med_fr = float(np.median(fr_errs))
    med_r = float(np.median(ratio_errs))
    passed = (
        valid_perm
        and pred_order == gt_order
        and tau >= float(gt.get("min_kendall_tau", 1.0))
        and valid_estimates
        and median_within_limit(pred_est, gt_est, "froude_number", gt.get("max_median_rel_err_froude", 0.25))
        and median_within_limit(pred_est, gt_est, "conjugate_depth_ratio", gt.get("max_median_rel_err_ratio", 0.25))
    )
    Path(args.reward).write_text("1\n" if passed else "0\n")
    Path(args.report).write_text(json.dumps({
        "passed": passed,
        "valid_permutation": valid_perm,
        "valid_estimates": valid_estimates,
        "kendall_tau": round(tau, 4),
        "median_rel_err_froude": round(med_fr, 4),
        "median_rel_err_ratio": round(med_r, 4),
        "per_clip": per_clip,
    }, indent=2))


def unique_object(pairs):
    """Compare decoded names within one object without rewriting unique keys."""
    if len({key.strip() for key, _ in pairs}) != len(pairs):
        raise ValueError("duplicate or whitespace-colliding JSON key")
    return dict(pairs)


if __name__ == "__main__":
    main()
