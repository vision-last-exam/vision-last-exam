#!/usr/bin/env python3
"""Stdlib-only verifier for trans-uav-gravity-accel-001."""
import argparse
import json
import math
import re
from fractions import Fraction
from pathlib import Path


def reject_dup_keys(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise ValueError(f"duplicate JSON key: {k}")
        out[k] = v
    return out


def rank_list(vals):
    order = sorted(range(len(vals)), key=lambda i: vals[i])
    ranks = [0.0] * len(vals)
    i = 0
    while i < len(vals):
        j = i
        while j + 1 < len(vals) and vals[order[j + 1]] == vals[order[i]]:
            j += 1
        avg_r = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            ranks[order[k]] = avg_r
        i = j + 1
    return ranks


def spearman_rho(x, y):
    rx, ry = rank_list(x), rank_list(y)
    mx, my = sum(rx) / len(rx), sum(ry) / len(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    dx = math.sqrt(sum((a - mx) ** 2 for a in rx))
    dy = math.sqrt(sum((b - my) ** 2 for b in ry))
    return (num / (dx * dy)) if (dx > 0 and dy > 0) else 0.0


def parse_clip_num(k):
    if not isinstance(k, str):
        return None
    m = re.fullmatch(r"(?:CLIP_)?([0-9]{1,2})", k.strip(), re.IGNORECASE)
    return str(int(m.group(1))) if m else None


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

    gt_data = json.loads(Path(args.gt).read_text(encoding="utf-8"))
    gt_map = gt_data["accelerations_m_s2"]
    reward_path = Path(args.reward)
    report_path = Path(args.report)

    pred_file = Path(args.pred)
    if not pred_file.exists():
        write_out(reward_path, report_path, 0, {"pass": False, "error": "missing answer.json"})
        return

    try:
        raw = json.loads(pred_file.read_text(encoding="utf-8"), object_pairs_hook=reject_dup_keys)
    except Exception as e:
        write_out(reward_path, report_path, 0, {"pass": False, "error": f"malformed json: {e}"})
        return

    if not isinstance(raw, dict):
        write_out(reward_path, report_path, 0, {"pass": False, "error": "root must be JSON object"})
        return

    src = raw
    for k in ("accelerations_m_s2", "predictions", "a_h_p95", "clips"):
        if k in raw and isinstance(raw[k], dict):
            src = raw[k]
            break

    norm_pred = {}
    raw_frac = {}
    for k, v in src.items():
        ck = parse_clip_num(k)
        if ck not in gt_map:
            write_out(reward_path, report_path, 0, {"pass": False, "error": f"unexpected clip key: {k}"})
            return
        try:
            fv = float(v) if type(v) in (int, float) else float("nan")
            valid = math.isfinite(fv) and fv >= 0
        except OverflowError:
            valid = False
        if not valid or ck in norm_pred:
            write_out(reward_path, report_path, 0, {"pass": False, "error": f"invalid or duplicate clip entry: {k}"})
            return
        norm_pred[ck] = fv
        raw_frac[ck] = Fraction(v) if type(v) is int else Fraction(str(fv))

    if any(ck not in norm_pred for ck in gt_map):
        missing = [ck for ck in gt_map if ck not in norm_pred]
        write_out(reward_path, report_path, 0, {"pass": False, "error": f"missing or invalid clips: {missing}"})
        return

    gt_vals = []
    pred_vals = []
    rel_errs = []
    abs_errs = []
    within = 0
    per_clip = {}
    ratios = []

    for ck in sorted(gt_map.keys(), key=int):
        g = float(gt_map[ck])
        p = float(norm_pred[ck])
        ae = abs(p - g)
        re_pct = (ae / g) * 100.0
        gf = Fraction(str(gt_map[ck]))
        diff = abs(raw_frac[ck] - gf)
        ratios.append(diff / gf)
        ok = (ratios[-1] <= Fraction(1, 5)) or (diff <= Fraction(35, 100))
        if ok:
            within += 1
        gt_vals.append(g)
        pred_vals.append(p)
        rel_errs.append(re_pct)
        abs_errs.append(ae)
        per_clip[ck] = {"gt": g, "pred": p, "abs_err": round(ae, 4), "rel_err_pct": round(re_pct, 2), "within_tol": ok}

    mre = sum(rel_errs) / len(rel_errs)
    mae = sum(abs_errs) / len(abs_errs)
    rho = spearman_rho(pred_vals, gt_vals)
    passed = (sum(ratios) <= len(ratios) * Fraction(15, 100)) and (within == len(gt_map)) and (rho >= 0.90)

    write_out(reward_path, report_path, 1 if passed else 0, {
        "pass": passed,
        "mre_pct": round(mre, 2),
        "mae_m_s2": round(mae, 4),
        "spearman_rho": round(rho, 4),
        "clips_within_tol": within,
        "total": len(gt_vals),
        "per_clip": per_clip,
    })


if __name__ == "__main__":
    main()
