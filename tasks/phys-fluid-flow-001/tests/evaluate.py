#!/usr/bin/env python3
"""Stdlib-only verifier for phys-fluid-flow-001."""
import argparse
import json
import re
from pathlib import Path


def reject_dup_keys(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise ValueError(f"duplicate JSON key: {k}")
        out[k] = v
    return out


def norm_clip(x):
    if isinstance(x, int) and not isinstance(x, bool):
        return f"Clip {x}"
    if not isinstance(x, str):
        return None
    m = re.fullmatch(r"(?:Clip\s*)?([0-9]{1,2})", x.strip(), re.IGNORECASE)
    return f"Clip {int(m.group(1))}" if m else None


def kendall_tau(a, b):
    pos_b = {v: i for i, v in enumerate(b)}
    ranks = [pos_b[v] for v in a]
    n = len(ranks)
    conc = disc = 0
    for i in range(n):
        for j in range(i + 1, n):
            if ranks[i] < ranks[j]:
                conc += 1
            else:
                disc += 1
    return (conc - disc) / (n * (n - 1) / 2) if n > 1 else 0.0


def spearman_rho(a, b):
    pos_b = {v: i for i, v in enumerate(b)}
    n = len(a)
    d2 = sum((i - pos_b[v]) ** 2 for i, v in enumerate(a))
    return 1.0 - (6.0 * d2) / (n * (n * n - 1)) if n > 1 else 0.0


def write_out(reward_path: Path, report_path: Path, reward: int, report: dict):
    reward_path.write_text(f"{reward}\n", encoding="utf-8")
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", required=True)
    ap.add_argument("--pred", required=True)
    ap.add_argument("--reward", required=True)
    ap.add_argument("--report", required=True)
    args = ap.parse_args()

    gt = json.loads(Path(args.gt).read_text(encoding="utf-8"))
    gt_order = gt["ascending_temperature_order"]
    n = len(gt_order)
    reward_path = Path(args.reward)
    report_path = Path(args.report)

    pred_file = Path(args.pred)
    if not pred_file.exists():
        write_out(reward_path, report_path, 0, {"pass": False, "error": "missing answer.json"})
        return

    try:
        pred_data = json.loads(pred_file.read_text(encoding="utf-8"), object_pairs_hook=reject_dup_keys)
    except Exception as e:
        write_out(reward_path, report_path, 0, {"pass": False, "error": f"malformed json: {e}"})
        return

    raw_order = None
    if isinstance(pred_data, dict):
        for k in ("ascending_temperature_order", "ascending_wall_temperature_order", "order", "ranking"):
            if k in pred_data and isinstance(pred_data[k], list):
                raw_order = pred_data[k]
                break
    elif isinstance(pred_data, list):
        raw_order = pred_data

    if not isinstance(raw_order, list) or len(raw_order) != n:
        write_out(reward_path, report_path, 0, {"pass": False, "error": f"expected list of {n} clip labels"})
        return

    pred_order = [norm_clip(x) for x in raw_order]
    if any(x is None for x in pred_order) or set(pred_order) != set(gt_order):
        write_out(reward_path, report_path, 0, {
            "pass": False,
            "error": "prediction is not a valid permutation of Clip 1..Clip 6",
            "pred_order": pred_order,
        })
        return

    exact_positions = sum(1 for p, g in zip(pred_order, gt_order) if p == g)
    tau = round(kendall_tau(pred_order, gt_order), 4)
    rho = round(spearman_rho(pred_order, gt_order), 4)
    passed = (pred_order == gt_order)
    write_out(reward_path, report_path, 1 if passed else 0, {
        "pass": passed,
        "exact_positions": exact_positions,
        "total": n,
        "kendall_tau": tau,
        "spearman_rho": rho,
        "pred_order": pred_order,
        "gt_order": gt_order,
    })


if __name__ == "__main__":
    main()
