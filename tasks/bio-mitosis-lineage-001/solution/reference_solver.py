#!/usr/bin/env python3
"""Independent classical computational-microscopy solver for bio-mitosis-lineage-001.

Reads ONLY workspace assets (frames/frame_000.png..frame_059.png and queries.json)
using pure numpy, scipy, opencv-python-headless, and Pillow. Never accesses tests/gt.json.
"""

import argparse
import json
import math
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from scipy.ndimage import (
    binary_fill_holes,
    distance_transform_edt,
    find_objects,
    gaussian_filter,
    maximum_filter,
)
from scipy.optimize import linear_sum_assignment


def load_grayscale_frame(path: Path) -> np.ndarray:
    with Image.open(path) as im:
        return np.asarray(im.convert("L"), dtype=np.uint8)


def segment_nuclei(img_u8: np.ndarray) -> list[dict]:
    """Segment H2B-GFP fluorescence cell nuclei via background opening + watershed."""
    img = img_u8.astype(np.float32)
    h, w = img.shape

    # Smooth illumination background estimated via morphological opening on a 4x downsampled grid.
    small = cv2.resize(img, (w // 4, h // 4), interpolation=cv2.INTER_AREA)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))
    bg_small = cv2.morphologyEx(small, cv2.MORPH_OPEN, kernel)
    bg_small = cv2.GaussianBlur(bg_small, (9, 9), 0)
    bg = cv2.resize(bg_small, (w, h), interpolation=cv2.INTER_LINEAR)

    sig = np.maximum(img - bg, 0.0)
    sig_sm = cv2.GaussianBlur(sig, (5, 5), 1.2)

    # Robust noise-adaptive foreground threshold on the background-dominated lower 70% pixels.
    p70 = float(np.percentile(sig_sm, 70))
    bg_vals = sig_sm[sig_sm <= p70]
    med = float(np.median(bg_vals))
    mad = float(np.median(np.abs(bg_vals - med))) * 1.4826
    thr = max(med + 4.5 * max(mad, 0.8), 6.0)

    fg = binary_fill_holes(sig_sm > thr)
    n_cc, cc, stats, _ = cv2.connectedComponentsWithStats(fg.astype(np.uint8), connectivity=8)
    clean_fg = np.zeros((h, w), dtype=np.uint8)
    for cid in range(1, n_cc):
        if stats[cid, cv2.CC_STAT_AREA] >= 35:
            clean_fg[cc == cid] = 1

    if not clean_fg.any():
        return []

    # Combine distance transform and normalized fluorescence intensity to split touching nuclei.
    dist = distance_transform_edt(clean_fg)
    dist_sm = gaussian_filter(dist, sigma=1.5)
    p90_fg = float(np.percentile(sig_sm[clean_fg > 0], 90)) + 1e-6
    score = dist_sm * (0.55 + 0.45 * np.minimum(sig_sm / p90_fg, 2.0))
    score = gaussian_filter(score, sigma=1.1)

    loc_max = (score == maximum_filter(score, size=13)) & (clean_fg > 0) & (dist >= 2.2)
    my, mx = np.where(loc_max)
    order = np.argsort(-score[my, mx])

    markers = np.zeros((h, w), dtype=np.int32)
    next_id = 1
    kept_seeds: list[tuple[int, int]] = []
    for idx in order:
        y, x = int(my[idx]), int(mx[idx])
        if all((y - ky) ** 2 + (x - kx) ** 2 >= 81 for ky, kx in kept_seeds):
            kept_seeds.append((y, x))
            markers[y, x] = next_id
            next_id += 1

    # Guarantee at least one marker inside every connected foreground region.
    n_cc2, cc2 = cv2.connectedComponents(clean_fg, connectivity=8)
    for cid in range(1, n_cc2):
        cm = cc2 == cid
        if not (markers[cm] > 0).any():
            ys, xs = np.where(cm)
            best = int(np.argmax(score[ys, xs]))
            markers[ys[best], xs[best]] = next_id
            next_id += 1

    bg_label = next_id
    ws_markers = markers.copy()
    ws_markers[clean_fg == 0] = bg_label
    sc_max = float(score.max()) if float(score.max()) > 0 else 1.0
    inv = np.clip(255.0 * (1.0 - score / sc_max), 0, 255).astype(np.uint8)
    cv2.watershed(cv2.merge([inv, inv, inv]), ws_markers)
    ws_markers[(clean_fg == 0) | (ws_markers == bg_label) | (ws_markers < 0)] = 0

    dets: list[dict] = []
    for mid, sl in enumerate(find_objects(ws_markers), start=1):
        if sl is None:
            continue
        sub_m = ws_markers[sl] == mid
        area = int(sub_m.sum())
        if area < 30:
            continue
        sub_s = sig[sl]
        ly, lx = np.where(sub_m)
        y0, x0 = sl[0].start, sl[1].start
        vals = sub_s[ly, lx]
        w_sum = float(vals.sum())
        if w_sum > 1e-6:
            cx = float(((lx + x0) * vals).sum() / w_sum)
            cy = float(((ly + y0) * vals).sum() / w_sum)
        else:
            cx = float((lx + x0).mean())
            cy = float((ly + y0).mean())
        dets.append(
            {
                "cx": cx,
                "cy": cy,
                "area": area,
                "mean_sig": float(vals.mean()),
                "peak_sig": float(vals.max()),
            }
        )
    return dets


def track_colony_lineages(
    frames_dets: list[list[dict]], width: int, height: int
) -> tuple[list[list[tuple[int, dict]]], list[dict[int, dict]], dict[int, tuple[str, int, int]]]:
    """Two-pass global multi-object tracking + mitosis split graph reconstruction."""
    num_frames = len(frames_dets)
    tracklets: list[list[tuple[int, dict]]] = []
    active: list[int] = []

    # Pass 1: Global optimal 1-to-1 frame-to-frame Hungarian association (up to 2-frame coasting).
    for t in range(num_frames):
        dets = frames_dets[t]
        if t == 0:
            for d in dets:
                tracklets.append([(0, d)])
                active.append(len(tracklets) - 1)
            continue

        cand_active = [tid for tid in active if tracklets[tid][-1][0] >= t - 3]
        n_a, n_d = len(cand_active), len(dets)
        matched_a: set[int] = set()
        matched_d: set[int] = set()

        if n_a > 0 and n_d > 0:
            big = 1e6
            cost = np.full((n_a, n_d), big, dtype=np.float64)
            for i, tid in enumerate(cand_active):
                last_t, last_d = tracklets[tid][-1]
                dt = t - last_t
                if len(tracklets[tid]) >= 2 and dt == 1:
                    prev_t, prev_d = tracklets[tid][-2]
                    pdt = max(1, last_t - prev_t)
                    vx = 0.4 * (last_d["cx"] - prev_d["cx"]) / pdt
                    vy = 0.4 * (last_d["cy"] - prev_d["cy"]) / pdt
                else:
                    vx = vy = 0.0
                px, py = last_d["cx"] + vx, last_d["cy"] + vy
                max_gate = 28.0 if dt == 1 else (26.0 if dt == 2 else 22.0)

                for j, d in enumerate(dets):
                    dist_pred = math.hypot(d["cx"] - px, d["cy"] - py)
                    dist_raw = math.hypot(d["cx"] - last_d["cx"], d["cy"] - last_d["cy"])
                    if min(dist_pred, dist_raw) <= max_gate:
                        int_pen = 6.0 * abs(
                            math.log((d["mean_sig"] + 10.0) / (last_d["mean_sig"] + 10.0))
                        )
                        gap_pen = 9.0 * (dt - 1)
                        cost[i, j] = dist_pred + int_pen + gap_pen

            row_idx, col_idx = linear_sum_assignment(cost)
            for i, j in zip(row_idx, col_idx):
                if cost[i, j] < big * 0.5:
                    tid = cand_active[i]
                    tracklets[tid].append((t, dets[j]))
                    matched_a.add(tid)
                    matched_d.add(j)

        new_active = [
            tid for tid in cand_active if tid in matched_a or tracklets[tid][-1][0] >= t - 2
        ]
        for j, d in enumerate(dets):
            if j not in matched_d:
                tracklets.append([(t, d)])
                new_active.append(len(tracklets) - 1)
        active = new_active

    tr_by_t = [{t: d for t, d in tr} for tr in tracklets]

    # Pass 2: Stitch short fragmentation gaps and link persistent daughter tracklets to parents.
    parent_of: dict[int, tuple[str, int, int]] = {}
    last_div_frame: dict[int, int] = {}
    ended_used: set[int] = set()

    new_tids = sorted(
        [tid for tid, tr in enumerate(tracklets) if tr[0][0] >= 1],
        key=lambda tid: tracklets[tid][0][0],
    )

    def near_border(det: dict, margin: float) -> bool:
        return min(det["cx"], width - 1 - det["cx"], det["cy"], height - 1 - det["cy"]) < margin

    for b_tid in new_tids:
        tr_b = tracklets[b_tid]
        t0 = tr_b[0][0]
        t_last = tr_b[-1][0]
        b0 = tr_b[0][1]
        b_last = tr_b[-1][1]
        if near_border(b0, 16.0):
            continue

        # 1. Check short continuation gap from a recently terminated tracklet (1..4 frames).
        best_gap = None
        for a_tid, tr_a in enumerate(tracklets):
            if a_tid == b_tid or a_tid in ended_used:
                continue
            ta_end = tr_a[-1][0]
            if 1 <= t0 - ta_end <= 4:
                a_end = tr_a[-1][1]
                dist = math.hypot(b0["cx"] - a_end["cx"], b0["cy"] - a_end["cy"])
                if dist <= 26.0 and (best_gap is None or dist < best_gap[0]):
                    best_gap = (dist, a_tid)
        if best_gap is not None:
            ended_used.add(best_gap[1])
            parent_of[b_tid] = ("continue", best_gap[1], t0)
            continue

        # True post-mitotic daughters persist biologically (not short segmentation splinters).
        persists = (t_last == num_frames - 1) or (len(tr_b) >= 8) or near_border(b_last, 20.0)
        if not persists:
            continue

        # 2. Match symmetric sister-nuclei emergence around a dividing parent nucleus.
        best_mit = None
        for p_tid in range(len(tracklets)):
            if p_tid == b_tid:
                continue
            if (t0 - 1) not in tr_by_t[p_tid] or t0 not in tr_by_t[p_tid]:
                continue
            # Cell-cycle refractory constraint (HeLa division interval >> 18 frames).
            if p_tid in last_div_frame and (t0 - last_div_frame[p_tid]) < 18:
                continue
            if (
                p_tid in parent_of
                and parent_of[p_tid][0] == "mitosis"
                and (t0 - parent_of[p_tid][2]) < 18
            ):
                continue

            p_prev = tr_by_t[p_tid][t0 - 1]
            d_pb = math.hypot(b0["cx"] - p_prev["cx"], b0["cy"] - p_prev["cy"])
            if d_pb > 34.0:
                continue

            sis = tr_by_t[p_tid][t0]
            d_sis_b = math.hypot(b0["cx"] - sis["cx"], b0["cy"] - sis["cy"])
            if not (12.0 <= d_sis_b <= 50.0):
                continue

            mid_x = 0.5 * (b0["cx"] + sis["cx"])
            mid_y = 0.5 * (b0["cy"] + sis["cy"])
            mid_err = math.hypot(mid_x - p_prev["cx"], mid_y - p_prev["cy"])
            if mid_err > 18.0:
                continue

            sis_int_diff = abs(
                math.log((b0["mean_sig"] + 10.0) / (sis["mean_sig"] + 10.0))
            )
            if sis_int_diff > 1.2:
                continue

            peaks_recent = [
                tr_by_t[p_tid][tt]["peak_sig"]
                for tt in range(max(0, t0 - 2), t0)
                if tt in tr_by_t[p_tid]
            ]
            peaks_base = [
                tr_by_t[p_tid][tt]["peak_sig"]
                for tt in range(max(0, t0 - 7), max(0, t0 - 2))
                if tt in tr_by_t[p_tid]
            ]
            cond_ratio = (
                max(peaks_recent) / max(float(np.median(peaks_base)), 10.0)
                if (peaks_recent and peaks_base)
                else 1.2
            )

            score = mid_err + 0.35 * d_pb + 5.0 * sis_int_diff - 4.0 * min(cond_ratio, 2.5)
            if best_mit is None or score < best_mit[0]:
                best_mit = (score, p_tid)

        if best_mit is not None and best_mit[0] <= 24.0:
            _, p_tid = best_mit
            parent_of[b_tid] = ("mitosis", p_tid, t0)
            last_div_frame[p_tid] = t0

    return tracklets, tr_by_t, parent_of


def solve_workspace(workspace: Path) -> dict:
    queries = json.loads((workspace / "queries.json").read_text(encoding="utf-8"))
    num_frames = int(queries["num_frames"])
    final_frame = int(queries["final_frame_index"])
    template = str(queries["frame_path_template"])
    width = int(queries["image_width"])
    height = int(queries["image_height"])

    frames_dets: list[list[dict]] = []
    for t in range(num_frames):
        frame_path = workspace / template.format(index=t)
        img = load_grayscale_frame(frame_path)
        frames_dets.append(segment_nuclei(img))

    tracklets, tr_by_t, parent_of = track_colony_lineages(frames_dets, width, height)

    # Pre-index child links for lineage traversal.
    children_map: dict[int, list[tuple[str, int, int]]] = {}
    for c_tid, (kind, p_tid, mf) in parent_of.items():
        children_map.setdefault(p_tid, []).append((kind, c_tid, mf))

    # Match frame-0 seed centroids to frame-0 tracklets optimally.
    f0_tids = [tid for tid, tr in enumerate(tracklets) if tr[0][0] == 0]
    seeds = queries["seeds"]
    cost = np.zeros((len(seeds), len(f0_tids)), dtype=np.float64)
    for i, seed in enumerate(seeds):
        sx, sy = float(seed["initial_centroid"][0]), float(seed["initial_centroid"][1])
        for j, tid in enumerate(f0_tids):
            d0 = tracklets[tid][0][1]
            cost[i, j] = math.hypot(d0["cx"] - sx, d0["cy"] - sy)
    row_idx, col_idx = linear_sum_assignment(cost)
    seed_to_tid = {seeds[i]["seed_id"]: f0_tids[j] for i, j in zip(row_idx, col_idx)}

    lineages_out: dict[str, dict] = {}
    for seed in seeds:
        sid = seed["seed_id"]
        root_tid = seed_to_tid[sid]
        queue = [root_tid]
        members = {root_tid}
        mitosis_frames: list[int] = []
        while queue:
            u = queue.pop(0)
            for kind, c_tid, mf in children_map.get(u, []):
                if c_tid not in members:
                    members.add(c_tid)
                    queue.append(c_tid)
                    if kind == "mitosis":
                        mitosis_frames.append(int(mf))

        mitosis_frames.sort()
        final_centroids = []
        for m_tid in members:
            if final_frame in tr_by_t[m_tid]:
                d = tr_by_t[m_tid][final_frame]
                final_centroids.append([round(float(d["cx"]), 2), round(float(d["cy"]), 2)])
        final_centroids.sort(key=lambda pt: (pt[0], pt[1]))

        lineages_out[sid] = {
            "divided": len(mitosis_frames) > 0,
            "mitosis_frames": mitosis_frames,
            "final_descendant_count": len(final_centroids),
            "final_centroids": final_centroids,
        }

    return {"lineages": lineages_out}


def main() -> None:
    ap = argparse.ArgumentParser(description="Reference solver for bio-mitosis-lineage-001")
    ap.add_argument("--workspace", default="/workspace", help="Path to workspace directory")
    ap.add_argument("--output", default=None, help="Output JSON path (default: <workspace>/answer.json)")
    args = ap.parse_args()

    workspace = Path(args.workspace)
    output_path = Path(args.output) if args.output else (workspace / "answer.json")
    result = solve_workspace(workspace)
    output_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
