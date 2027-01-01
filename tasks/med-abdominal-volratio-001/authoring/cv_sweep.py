#!/usr/bin/env python3
"""Wide-parameter classical CV anti-shortcut sweep for med-abdominal-volratio-001 (42 configs, N=16)."""
import json
from pathlib import Path
import cv2
import numpy as np

TASK = Path(__file__).resolve().parent.parent
gt = json.loads((TASK / "tests/gt.json").read_text())["ranked_cases"]
cases = sorted(gt)
N = len(cases)

vols = {}
for c in cases:
    sls = [cv2.imread(str(TASK / f"environment/assets/{c}/slice_{i:02d}.jpg"), cv2.IMREAD_GRAYSCALE) for i in range(1, 17)]
    vols[c] = np.stack(sls, axis=0)


def kendall_tau(pred, truth):
    pos = {c: i for i, c in enumerate(truth)}
    r = [pos[c] for c in pred]
    conc = sum(1 for i in range(len(r)) for j in range(i + 1, len(r)) if r[i] < r[j])
    tot = len(r) * (len(r) - 1) / 2.0
    return (2 * conc - tot) / tot


def eval_scores(scores, family, cfg):
    for direction, rev in [("asc", False), ("desc", True)]:
        order = sorted(cases, key=lambda c: scores[c], reverse=rev)
        tau = kendall_tau(order, gt)
        exact = sum(1 for a, b in zip(order, gt) if a == b)
        passed = int(order == gt)
        results.append({
            "family": family,
            "config": f"{cfg}_{direction}",
            "exact": exact,
            "kendall_tau": round(tau, 4),
            "reward": passed,
        })


results = []
for stat_name in ["mean_gray", "std_gray", "p75_gray", "p90_gray", "body_area_gt40", "bright_area_gt140", "soft_tissue_100_180", "edge_density"]:
    sc = {}
    for c in cases:
        v = vols[c]
        if stat_name == "mean_gray": val = float(v.mean())
        elif stat_name == "std_gray": val = float(v.std())
        elif stat_name == "p75_gray": val = float(np.percentile(v, 75))
        elif stat_name == "p90_gray": val = float(np.percentile(v, 90))
        elif stat_name == "body_area_gt40": val = float((v > 40).mean())
        elif stat_name == "bright_area_gt140": val = float((v > 140).mean())
        elif stat_name == "soft_tissue_100_180": val = float(((v >= 100) & (v <= 180)).mean())
        else:
            val = float(np.mean([cv2.Canny(s, 50, 150).mean() for s in v]))
        sc[c] = val
    eval_scores(sc, "global_stats", stat_name)

for lo, hi, tag in [
    (110, 210, "band_110_210"),
    (125, 225, "band_125_225"),
    (140, 235, "band_140_235"),
    (155, 240, "band_155_240"),
    (105, 175, "band_105_175"),
    (120, 195, "band_120_195"),
    (0, 0, "otsu"),
]:
    sc = {}
    for c in cases:
        v = vols[c]
        if tag == "otsu":
            body = v[v > 30]
            thr, _ = cv2.threshold(body.astype(np.uint8), 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            m = (v >= thr) & (v <= 245)
        else:
            m = (v >= lo) & (v <= hi)
        sp_proxy = float(m[1:11, 130:290, 240:355].sum())
        kd_proxy = float(m[4:14, 175:300, 90:175].sum() + m[4:14, 175:300, 205:290].sum())
        sc[c] = sp_proxy / max(kd_proxy, 1.0)
    eval_scores(sc, "quadrant_roi_ratio", tag)

for thr_lo, thr_hi, mode in [
    (115, 230, "right_vs_left_115_230"),
    (135, 240, "right_vs_left_135_240"),
    (115, 230, "sup_right_vs_inf_mid_115_230"),
    (140, 240, "sup_right_vs_inf_mid_140_240"),
    (115, 220, "cc_largest_right_vs_bilat_115_220"),
    (140, 235, "cc_largest_right_vs_bilat_140_235"),
]:
    sc = {}
    for c in cases:
        v = vols[c]
        m = ((v >= thr_lo) & (v <= thr_hi)).astype(np.uint8)
        if mode.startswith("right_vs_left"):
            val = float(m[:, 100:310, 192:360].sum()) / max(1.0, float(m[:, 100:310, 24:192].sum()))
        elif mode.startswith("sup_right"):
            val = float(m[:8, 120:300, 220:360].sum()) / max(1.0, float(m[6:14, 160:300, 80:300].sum()))
        else:
            sp_sum, kd_sum = 0.0, 0.0
            for s in range(16):
                for box, acc in [(m[s, 130:290, 245:355], "sp"), (m[s, 175:300, 90:175], "kd"), (m[s, 175:300, 205:290], "kd")]:
                    n_lbl, _, stats, _ = cv2.connectedComponentsWithStats(box, connectivity=8)
                    area = int(stats[1:, cv2.CC_STAT_AREA].max()) if n_lbl > 1 else 0
                    if acc == "sp": sp_sum += area
                    else: kd_sum += area
            val = sp_sum / max(kd_sum, 1.0)
        sc[c] = val
    eval_scores(sc, "hemisphere_cc_ratio", mode)

best = max(results, key=lambda x: (x["reward"], x["kendall_tau"]))
passed = sum(r["reward"] for r in results)
print(f"Task 3 v2 Wide-Parameter Classical CV Sweep: {len(results)} configs tested | passed={passed}/{len(results)} | best_tau={best['kendall_tau']:+.4f} exact={best['exact']}/{N} ({best['family']}:{best['config']})")
(TASK / "authoring/cv_sweep_results.json").write_text(json.dumps({
    "total_configs": len(results),
    "configs_passing": passed,
    "best_kendall_tau": best["kendall_tau"],
    "best_exact": best["exact"],
    "total_cases": N,
    "best_config": f"{best['family']}:{best['config']}",
    "results": results,
}, indent=2) + "\n")
