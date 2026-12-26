#!/usr/bin/env python3
"""Strict deterministic verifier for bio-mitosis-lineage-001."""

import argparse
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import binary_dilation
from scipy.optimize import linear_sum_assignment

REQUIRED_SEED_FIELDS = {
    "divided",
    "mitosis_frames",
    "final_descendant_count",
    "final_centroids",
}


def _reject_duplicate_keys(pairs: list[tuple[str, object]]) -> dict:
    obj: dict = {}
    for k, v in pairs:
        if k in obj:
            raise ValueError(f"Duplicate JSON key detected: {k!r}")
        obj[k] = v
    return obj


def _reject_non_finite_constant(token: str) -> None:
    raise ValueError(f"Non-finite JSON constant not allowed: {token!r}")


def load_strict_json(path: Path) -> object:
    text = path.read_text(encoding="utf-8")
    return json.loads(
        text,
        object_pairs_hook=_reject_duplicate_keys,
        parse_constant=_reject_non_finite_constant,
    )


def write_outputs(reward_path: Path, report_path: Path, reward: int, report: dict) -> None:
    reward_path.write_text(f"{reward}\n", encoding="utf-8")
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


def match_mitosis_events(pred_frames: list[int], gt_frames: list[int], tol: int) -> tuple[int, list[int]]:
    """Optimal 1-to-1 temporal matching within +/-tol frames for event-level F1 and MAE."""
    if not pred_frames or not gt_frames:
        return 0, []
    big = 1e6
    cost = np.full((len(pred_frames), len(gt_frames)), big, dtype=np.float64)
    for i, pf in enumerate(pred_frames):
        for j, gf in enumerate(gt_frames):
            err = abs(pf - gf)
            if err <= tol:
                cost[i, j] = float(err)
    ri, ci = linear_sum_assignment(cost)
    errs = []
    for i, j in zip(ri, ci):
        if cost[i, j] < big * 0.5:
            errs.append(int(abs(pred_frames[i] - gt_frames[j])))
    return len(errs), errs


def main() -> None:
    ap = argparse.ArgumentParser(description="Deterministic verifier for bio-mitosis-lineage-001")
    ap.add_argument("--gt", required=True)
    ap.add_argument("--pred", required=True)
    ap.add_argument("--reward", required=True)
    ap.add_argument("--report", required=True)
    args = ap.parse_args()

    gt_path = Path(args.gt)
    pred_path = Path(args.pred)
    reward_path = Path(args.reward)
    report_path = Path(args.report)

    gt = json.loads(gt_path.read_text(encoding="utf-8"))
    meta = gt["meta"]
    gt_lineages = gt["lineages"]

    if not pred_path.exists():
        write_outputs(
            reward_path,
            report_path,
            0,
            {"reward": 0, "error": "missing answer.json"},
        )
        return

    try:
        pred = load_strict_json(pred_path)
    except Exception as exc:
        write_outputs(
            reward_path,
            report_path,
            0,
            {"reward": 0, "error": f"invalid JSON: {exc}"},
        )
        return

    if not isinstance(pred, dict) or set(pred.keys()) != {"lineages"}:
        write_outputs(
            reward_path,
            report_path,
            0,
            {
                "reward": 0,
                "error": "root JSON object must contain exact key set {'lineages'}",
            },
        )
        return

    pred_lineages = pred["lineages"]
    expected_seeds = set(gt_lineages.keys())
    if not isinstance(pred_lineages, dict) or set(pred_lineages.keys()) != expected_seeds:
        missing = sorted(expected_seeds - set(pred_lineages.keys())) if isinstance(pred_lineages, dict) else sorted(expected_seeds)
        extra = sorted(set(pred_lineages.keys()) - expected_seeds) if isinstance(pred_lineages, dict) else []
        write_outputs(
            reward_path,
            report_path,
            0,
            {
                "reward": 0,
                "error": "seed key mismatch inside 'lineages'",
                "missing_seeds": missing,
                "extra_seeds": extra,
            },
        )
        return

    mask_path = gt_path.parent / meta["final_instance_mask"]
    inst_mask = np.asarray(Image.open(mask_path))
    height, width = int(meta["image_height"]), int(meta["image_width"])
    if inst_mask.shape != (height, width):
        raise RuntimeError(f"Unexpected mask shape {inst_mask.shape} != {(height, width)}")

    mit_tol = int(meta["mitosis_frame_tolerance"])
    dil_px = int(meta["mask_dilation_px"])
    min_rad = float(meta["min_centroid_radius_px"])
    final_frame = int(meta["final_frame_index"])

    yy, xx = np.ogrid[-dil_px : dil_px + 1, -dil_px : dil_px + 1]
    disk = (xx * xx + yy * yy) <= (dil_px * dil_px)

    lineages_passed = 0
    division_correct = 0
    count_correct = 0
    total_mit_tp = 0
    total_mit_pred = 0
    total_mit_gt = 0
    all_mit_errs: list[int] = []
    total_desc_matched = 0
    total_desc_gt = 0
    all_centroid_errs: list[float] = []
    schema_errors: list[str] = []
    per_seed: dict[str, dict] = {}

    for sid in sorted(gt_lineages.keys()):
        g = gt_lineages[sid]
        p = pred_lineages[sid]
        seed_errs: list[str] = []

        if not isinstance(p, dict) or set(p.keys()) != REQUIRED_SEED_FIELDS:
            schema_errors.append(f"{sid}: expected exact keys {sorted(REQUIRED_SEED_FIELDS)}")
            per_seed[sid] = {"passed": False, "errors": ["invalid seed object keys"]}
            total_mit_gt += len(g["mitosis_frames"])
            total_desc_gt += len(g["final_descendants"])
            continue

        p_div = p["divided"]
        p_mits = p["mitosis_frames"]
        p_cnt = p["final_descendant_count"]
        p_pts = p["final_centroids"]

        # Strict type and invariant checks.
        if not isinstance(p_div, bool):
            seed_errs.append("divided must be boolean")
        if not isinstance(p_mits, list) or any(
            not (isinstance(m, int) and not isinstance(m, bool)) or m < 1 or m > final_frame
            for m in p_mits
        ):
            seed_errs.append(f"mitosis_frames must be list of ints in [1, {final_frame}]")
        elif p_mits != sorted(p_mits):
            seed_errs.append("mitosis_frames must be sorted in ascending order")
        if isinstance(p_div, bool) and isinstance(p_mits, list) and p_div != (len(p_mits) > 0):
            seed_errs.append("divided flag inconsistent with mitosis_frames")
        if not (isinstance(p_cnt, int) and not isinstance(p_cnt, bool)) or p_cnt < 0:
            seed_errs.append("final_descendant_count must be non-negative int")

        parsed_pts: list[tuple[float, float]] = []
        if not isinstance(p_pts, list):
            seed_errs.append("final_centroids must be list of [x, y]")
        else:
            for pt in p_pts:
                if not (isinstance(pt, list) and len(pt) == 2):
                    seed_errs.append("each final_centroid must be [x, y]")
                    break
                x_raw, y_raw = pt[0], pt[1]
                if (
                    isinstance(x_raw, bool)
                    or isinstance(y_raw, bool)
                    or not isinstance(x_raw, (int, float))
                    or not isinstance(y_raw, (int, float))
                ):
                    seed_errs.append("centroid coordinates must be numbers")
                    break
                fx, fy = float(x_raw), float(y_raw)
                if not (math.isfinite(fx) and math.isfinite(fy)):
                    seed_errs.append("non-finite centroid coordinate")
                    break
                if not (0.0 <= fx < width and 0.0 <= fy < height):
                    seed_errs.append(f"out-of-bounds centroid ({fx}, {fy})")
                    break
                parsed_pts.append((fx, fy))
            if isinstance(p_cnt, int) and not isinstance(p_cnt, bool) and len(p_pts) != p_cnt:
                seed_errs.append("final_descendant_count != len(final_centroids)")

        if seed_errs:
            schema_errors.extend([f"{sid}: {e}" for e in seed_errs])
            per_seed[sid] = {"passed": False, "errors": seed_errs}
            total_mit_gt += len(g["mitosis_frames"])
            total_desc_gt += len(g["final_descendants"])
            continue

        # 1. Division status
        div_ok = p_div == bool(g["divided"])
        if div_ok:
            division_correct += 1

        # 2. Mitosis frames
        g_mits = list(g["mitosis_frames"])
        tp, m_errs = match_mitosis_events(p_mits, g_mits, mit_tol)
        total_mit_tp += tp
        total_mit_pred += len(p_mits)
        total_mit_gt += len(g_mits)
        all_mit_errs.extend(m_errs)
        mit_ok = (len(p_mits) == len(g_mits)) and (tp == len(g_mits))

        # 3. Final descendant count
        g_descs = g["final_descendants"]
        total_desc_gt += len(g_descs)
        cnt_ok = p_cnt == len(g_descs)
        if cnt_ok:
            count_correct += 1

        # 4. Optimal bipartite matching of final-frame centroids against CTC gold-truth masks
        matched_this_seed = 0
        seed_centroid_errs: list[float] = []
        centroid_ok = False
        if parsed_pts and g_descs:
            cost_mat = np.zeros((len(parsed_pts), len(g_descs)), dtype=np.float64)
            for i, (px, py) in enumerate(parsed_pts):
                for j, gd in enumerate(g_descs):
                    cost_mat[i, j] = math.hypot(px - gd["centroid"][0], py - gd["centroid"][1])
            ri, ci = linear_sum_assignment(cost_mat)
            all_hits = True
            for i, j in zip(ri, ci):
                px, py = parsed_pts[i]
                gd = g_descs[j]
                dist_px = float(cost_mat[i, j])
                ix, iy = int(round(px)), int(round(py))
                ix = max(0, min(width - 1, ix))
                iy = max(0, min(height - 1, iy))
                tid = int(gd["track_id"])
                tol_r = max(min_rad, float(gd["equiv_radius_px"]))
                dil_mask = binary_dilation(inst_mask == tid, structure=disk)
                in_mask = bool(dil_mask[iy, ix])
                if in_mask and dist_px <= tol_r:
                    matched_this_seed += 1
                    seed_centroid_errs.append(dist_px)
                    all_centroid_errs.append(dist_px)
                else:
                    all_hits = False
                    seed_centroid_errs.append(dist_px)
            centroid_ok = cnt_ok and all_hits and (matched_this_seed == len(g_descs))

        total_desc_matched += matched_this_seed
        seed_passed = div_ok and mit_ok and cnt_ok and centroid_ok
        if seed_passed:
            lineages_passed += 1

        per_seed[sid] = {
            "passed": seed_passed,
            "divided_ok": div_ok,
            "mitosis_ok": mit_ok,
            "count_ok": cnt_ok,
            "centroids_ok": centroid_ok,
            "pred_mitosis_frames": p_mits,
            "gt_mitosis_frames": g_mits,
            "pred_descendant_count": p_cnt,
            "gt_descendant_count": len(g_descs),
            "descendants_matched": matched_this_seed,
            "max_centroid_err_px": round(max(seed_centroid_errs), 3) if seed_centroid_errs else None,
        }

    total_seeds = len(gt_lineages)
    mit_prec = (total_mit_tp / total_mit_pred) if total_mit_pred > 0 else (1.0 if total_mit_gt == 0 else 0.0)
    mit_rec = (total_mit_tp / total_mit_gt) if total_mit_gt > 0 else 1.0
    mit_f1 = (2.0 * mit_prec * mit_rec / (mit_prec + mit_rec)) if (mit_prec + mit_rec) > 0 else 0.0

    reward = 1 if (not schema_errors and lineages_passed == total_seeds) else 0
    report = {
        "reward": reward,
        "lineages_passed": lineages_passed,
        "lineages_total": total_seeds,
        "lineage_pass_rate": round(lineages_passed / total_seeds, 4),
        "division_accuracy": round(division_correct / total_seeds, 4),
        "mitosis_tp": total_mit_tp,
        "mitosis_pred_total": total_mit_pred,
        "mitosis_gt_total": total_mit_gt,
        "mitosis_precision": round(mit_prec, 4),
        "mitosis_recall": round(mit_rec, 4),
        "mitosis_f1": round(mit_f1, 4),
        "mitosis_timing_mae_frames": round(float(np.mean(all_mit_errs)), 4) if all_mit_errs else None,
        "mitosis_timing_max_err_frames": int(max(all_mit_errs)) if all_mit_errs else None,
        "descendant_count_accuracy": round(count_correct / total_seeds, 4),
        "final_descendants_matched": total_desc_matched,
        "final_descendants_total": total_desc_gt,
        "final_descendant_accuracy": round(total_desc_matched / total_desc_gt, 4) if total_desc_gt else 0.0,
        "centroid_error_mean_px": round(float(np.mean(all_centroid_errs)), 3) if all_centroid_errs else None,
        "centroid_error_max_px": round(float(max(all_centroid_errs)), 3) if all_centroid_errs else None,
        "schema_errors": schema_errors,
        "per_seed": per_seed,
    }
    write_outputs(reward_path, report_path, reward, report)


if __name__ == "__main__":
    main()
