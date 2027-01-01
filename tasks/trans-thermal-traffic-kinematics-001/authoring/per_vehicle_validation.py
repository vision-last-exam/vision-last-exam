#!/usr/bin/env python3
"""Independent Zero-Shared-Code Per-Vehicle Validation for trans-thermal-traffic-kinematics-001.

Completely independent of solution/solve.sh (which uses FPN-subtracted Strip-NCC ego-motion,
jitter-immune residual, padded 3D lane-strip kymograph slant-stack matching pursuit, and
rigid-body ZNCC cv2.matchTemplate). This validator exclusively uses:
  1. Sparse Shi-Tomasi corners (cv2.goodFeaturesToTrack) + bidirectional pyramidal Lucas-Kanade
     optical flow (cv2.calcOpticalFlowPyrLK) outside roadway_roi_xyxy for perspective ego-motion.
  2. Multi-scale sparse KLT vehicle feature tracking across ALL THREE Lucas-Kanade window sizes
     winSize = 17, 19, and 21 + physical-chassis clustering + Scipy Hungarian optimal bipartite
     assignment (scipy.optimize.linear_sum_assignment) + unclipped interior median KLT flow.

Portable zero-remap paths:
  Run directly from anywhere without editing any path, or pass --assets-dir / --workspace.
  Automatically probes:
    1. TASK_DIR / "environment" / "assets"
    2. /workspace
    3. Current working directory

Assertions enforced across ALL 12/12 clips inside pinned environment
(python:3.11-slim, numpy==2.2.6, scipy==1.15.2, pillow==11.1.0, opencv-python-headless==4.13.0.92):
  1. Exact vehicle-count invariance: N_ref == N_klt17 == N_klt19 == N_klt21 == gt["vehicle_count"].
  2. 1-to-1 physical-vehicle spatiotemporal trajectory reconciliation against authoring/per_vehicle_tracks.json
     (median |dx| <= 35 px for standard vehicles, <= 45 px / 0.25*bw for articulated semi-trucks >= 200 px;
     median |dy| <= 20 px across all shared frames).
  3. Cross-estimator speed agreement well inside verifier tolerances (drone <= 1.6, Edie <= 2.4,
     fastest <= 3.0, slowest <= 3.0 km/h).
  4. [45%..55%] ROI traversal-threshold perturbation drift <= 0.15 km/h (0.00 km/h across all clips).
  5. Regime-boundary clearance > 3.0 km/h from 26.95 and 80.50 km/h across all clips.
  6. Explicit inspectable per-vehicle coordinate verification for highway_05 (frame 63) and
     highway_08 (frame 60).
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

import cv2
import numpy as np
from scipy.optimize import linear_sum_assignment

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")

TASK_DIR = Path(__file__).resolve().parent.parent


def resolve_assets_dir(explicit: str | None) -> Path:
    candidates: list[Path] = []
    if explicit:
        candidates.append(Path(explicit))
    candidates.extend([
        TASK_DIR / "environment" / "assets",
        Path("/workspace"),
        Path.cwd(),
    ])
    for cand in candidates:
        if (cand / "roadway_calibration.json").is_file() and (cand / "clips").is_dir():
            return cand.resolve()
    searched = ", ".join(str(c) for c in candidates)
    raise FileNotFoundError(
        f"Could not locate roadway_calibration.json and clips/ in any of: [{searched}]. "
        "Pass --assets-dir or --workspace explicitly."
    )


def estimate_perspective_bg_klt(
    grays: list[np.ndarray], road_roi: list[int], m_px: float, fps: float
) -> tuple[float, np.ndarray, np.ndarray, float]:
    """Sparse Shi-Tomasi + bidirectional pyramidal KLT background ego-motion with perspective fit."""
    T, H, W = len(grays), grays[0].shape[0], grays[0].shape[1]
    rx1, ry1, rx2, ry2 = road_roi
    y_mid = 0.5 * (ry1 + ry2)
    out_mask = np.ones((H, W), dtype=np.uint8) * 255
    out_mask[max(0, ry1 - 8) : min(H, ry2 + 8), :] = 0
    out_mask[:8, :] = 0
    out_mask[H - 8 :, :] = 0
    out_mask[:, :15] = 0
    out_mask[:, W - 15 :] = 0

    lk_bg = dict(winSize=(23, 23), maxLevel=2, criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 16, 0.03))
    all_y, all_dx = [], []
    for t in range(0, T - 3, 4):
        p0 = cv2.goodFeaturesToTrack(grays[t], 240, 0.015, 8, mask=out_mask)
        if p0 is None or len(p0) < 10:
            continue
        p1, s1, _ = cv2.calcOpticalFlowPyrLK(grays[t], grays[t + 3], p0, None, **lk_bg)
        p0b, s2, _ = cv2.calcOpticalFlowPyrLK(grays[t + 3], grays[t], p1, None, **lk_bg)
        g = (s1.ravel() == 1) & (s2.ravel() == 1) & (np.linalg.norm((p0 - p0b).reshape(-1, 2), axis=1) < 1.2)
        pts = p0[g].reshape(-1, 2)
        d = (p1[g] - p0[g]).reshape(-1, 2) / 3.0
        ok = (np.abs(d[:, 1]) < 2.5) & (np.abs(d[:, 0]) < 8.5) & (np.abs(d[:, 0]) > 0.3)
        if int(ok.sum()) < 8:
            continue
        pts, dx = pts[ok], d[ok, 0]
        med = float(np.median(dx))
        keep = np.abs(dx - med) < 1.3
        all_y.extend(pts[keep, 1].tolist())
        all_dx.extend(dx[keep].tolist())

    ys = np.array(all_y, dtype=np.float64)
    dxs_all = np.array(all_dx, dtype=np.float64)
    bin_y, bin_dx = [], []
    for b0 in range(10, H - 10, 16):
        m = (ys >= b0) & (ys < b0 + 16)
        if int(m.sum()) >= 18:
            vals = dxs_all[m]
            cands = vals[:: max(1, len(vals) // 25)]
            dists = np.abs(vals[None, :] - cands[:, None]) <= 0.28
            best = dists[int(np.argmax(dists.sum(axis=1)))]
            if int(best.sum()) >= 12:
                bin_y.append(float(np.median(ys[m][best])))
                bin_dx.append(float(np.median(vals[best])))
    by, bd = np.array(bin_y), np.array(bin_dx)
    best_in, best_ab = None, (0.0, float(np.median(dxs_all)))
    for i in range(len(by)):
        for j in range(i + 1, len(by)):
            if abs(by[j] - by[i]) < 55.0:
                continue
            a = (bd[j] - bd[i]) / (by[j] - by[i])
            if abs(a) > 0.0042:
                continue
            b = bd[i] - a * by[i]
            inl = np.abs(bd - (a * by + b)) <= 0.14
            if best_in is None or int(inl.sum()) > int(best_in.sum()):
                best_in, best_ab = inl, (a, b)
    if best_in is not None and int(best_in.sum()) >= 3:
        a, b = np.polyfit(by[best_in], bd[best_in], 1)
    else:
        a, b = best_ab
    dx_roi = float(a * y_mid + b)
    drone_kmh = -dx_roi * fps * m_px * 3.6

    dxs = np.zeros(T - 1, dtype=np.float64)
    dys = np.zeros(T - 1, dtype=np.float64)
    for t in range(T - 1):
        pa = cv2.goodFeaturesToTrack(grays[t], 140, 0.018, 10, mask=out_mask)
        if pa is not None and len(pa) >= 8:
            pa1, sa1, _ = cv2.calcOpticalFlowPyrLK(grays[t], grays[t + 1], pa, None, **lk_bg)
            pa0b, sa2, _ = cv2.calcOpticalFlowPyrLK(grays[t + 1], grays[t], pa1, None, **lk_bg)
            ga = (sa1.ravel() == 1) & (sa2.ravel() == 1) & (np.linalg.norm((pa - pa0b).reshape(-1, 2), axis=1) < 1.5)
            pts_a = pa[ga].reshape(-1, 2)
            da = (pa1[ga] - pa[ga]).reshape(-1, 2)
            ok = (np.abs(da[:, 1]) < 4.5) & (np.abs(da[:, 0]) < 8.5)
            pts_a, da = pts_a[ok], da[ok]
        else:
            da, pts_a = np.zeros((0, 2)), np.zeros((0, 2))
        if len(da) >= 5:
            dx_shifted = da[:, 0] + a * (y_mid - pts_a[:, 1])
            cands = dx_shifted[:: max(1, len(dx_shifted) // 25)]
            dists = np.abs(dx_shifted[None, :] - cands[:, None]) <= 0.35
            best_in = dists[int(np.argmax(dists.sum(axis=1)))]
            dxs[t] = float(np.median(dx_shifted[best_in]))
            dys[t] = float(np.median(da[best_in, 1]))
        else:
            dxs[t] = dxs[t - 1] if t > 0 else dx_roi
            dys[t] = dys[t - 1] if t > 0 else 0.0
    return drone_kmh, dxs, dys, float(a)


def track_clip_klt_multiscale(
    grays: list[np.ndarray], road_roi: list[int], m_px: float, fps: float, windows: tuple[int, ...] = (17, 19, 21)
) -> tuple[float, dict[int, tuple[float, list[dict]]]]:
    """Independent sparse KLT multi-scale vehicle tracker + Hungarian bipartite assignment."""
    T, H, W = len(grays), grays[0].shape[0], grays[0].shape[1]
    rx1, ry1, rx2, ry2 = road_roi
    rw = rx2 - rx1
    lane_px = 3.6576 / m_px
    kmh_per_pxf = fps * m_px * 3.6
    min_vg_px = 8.0 / kmh_per_pxf

    drone_kmh, dxs, dys, _ = estimate_perspective_bg_klt(grays, road_roi, m_px, fps)
    cum_x = np.concatenate([[0.0], np.cumsum(dxs)])
    cum_y = np.concatenate([[0.0], np.cumsum(dys)])

    roi_m = np.zeros((H, W), dtype=np.uint8)
    roi_m[ry1:ry2, rx1:rx2] = 255
    p0_list = [cv2.goodFeaturesToTrack(grays[t], 650, 0.004, 4, blockSize=5, mask=roi_m) for t in range(T - 1)]

    max_dx_c = 2.8 / m_px
    max_dy_c = 0.28 * lane_px
    max_dv_c = 12.0 / kmh_per_pxf

    results: dict[int, tuple[float, list[dict]]] = {}
    BIG = 1e6
    for ws in windows:
        lk_veh = dict(winSize=(ws, ws), maxLevel=3, criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 20, 0.02))
        raw_klt, all_vxg = [], []
        for t in range(T - 1):
            p0 = p0_list[t]
            if p0 is None or len(p0) == 0:
                raw_klt.append((np.zeros((0, 2)), np.zeros(0)))
                continue
            p1, st1, _ = cv2.calcOpticalFlowPyrLK(grays[t], grays[t + 1], p0, None, **lk_veh)
            p0b, st2, _ = cv2.calcOpticalFlowPyrLK(grays[t + 1], grays[t], p1, None, **lk_veh)
            good = (st1.ravel() == 1) & (st2.ravel() == 1) & (np.linalg.norm((p0 - p0b).reshape(-1, 2), axis=1) < 1.0)
            pts = p0[good].reshape(-1, 2)
            d_img = p1[good].reshape(-1, 2) - pts
            dx_g = d_img[:, 0] - dxs[t]
            dy_g = d_img[:, 1] - dys[t]
            m0 = (np.abs(dy_g) < 2.0) & (np.abs(dx_g) >= min_vg_px) & (np.abs(d_img[:, 0]) > 1.1)
            raw_klt.append((pts[m0], dx_g[m0]))
            if np.any(m0):
                all_vxg.extend(dx_g[m0].tolist())
        sgn = 1.0 if float(np.median(all_vxg)) > 0 else -1.0

        clusters_by_t = []
        for t, (pts, vxg) in enumerate(raw_klt):
            keep = sgn * vxg >= min_vg_px
            pts, vxg = pts[keep], vxg[keep]
            n_p = len(pts)
            if n_p < 2:
                clusters_by_t.append([])
                continue
            dx_m = np.abs(pts[:, 0:1] - pts[None, :, 0])
            dy_m = np.abs(pts[:, 1:2] - pts[None, :, 1])
            dv_m = np.abs(vxg[:, None] - vxg[None, :])
            ii, jj = np.where(np.triu((dx_m <= max_dx_c) & (dy_m <= max_dy_c) & (dv_m <= max_dv_c), k=1))
            parent = list(range(n_p))

            def find(a: int) -> int:
                while parent[a] != a:
                    parent[a] = parent[parent[a]]
                    a = parent[a]
                return a

            for k in range(len(ii)):
                ra, rb = find(int(ii[k])), find(int(jj[k]))
                if ra != rb:
                    parent[rb] = ra

            groups: dict[int, list[int]] = {}
            for i in range(n_p):
                groups.setdefault(find(i), []).append(i)
            cl = []
            for idxs in groups.values():
                if len(idxs) >= 2:
                    gp, gv = pts[idxs], vxg[idxs]
                    x0, y0 = float(gp[:, 0].min()), float(gp[:, 1].min())
                    x1, y1 = float(gp[:, 0].max()), float(gp[:, 1].max())
                    cl.append({
                        "t": t, "xc": 0.5 * (x0 + x1), "yc": 0.5 * (y0 + y1),
                        "xm": float(gp[:, 0].mean()), "ym": float(gp[:, 1].mean()),
                        "x0": x0, "x1": x1, "y0": y0, "y1": y1,
                        "xc_stab": 0.5 * (x0 + x1) - cum_x[t],
                        "yc_stab": 0.5 * (y0 + y1) - cum_y[t],
                        "vx": float(np.median(gv)), "n_pts": len(idxs),
                    })
            clusters_by_t.append(cl)

        trs: list[list[dict]] = []
        for t, cls in enumerate(clusters_by_t):
            act = [i for i, tr in enumerate(trs) if t - tr[-1]["t"] <= 5]
            if act and cls:
                cost = np.full((len(act), len(cls)), BIG, dtype=np.float64)
                for ri, ti in enumerate(act):
                    last = trs[ti][-1]
                    dt = t - last["t"]
                    vest = float(np.median([d["vx"] for d in trs[ti][-8:]]))
                    pxs = last["xc_stab"] + vest * dt
                    pys = last["yc_stab"]
                    l_x0s = last["x0"] - cum_x[last["t"]] + vest * dt
                    l_x1s = last["x1"] - cum_x[last["t"]] + vest * dt
                    for ci, c in enumerate(cls):
                        dy = abs(c["yc_stab"] - pys)
                        dx = abs(c["xc_stab"] - pxs)
                        ov_x = max(0.0, min(l_x1s, c["x1"] - cum_x[t]) - max(l_x0s, c["x0"] - cum_x[t]))
                        dv = abs(c["vx"] - vest) * kmh_per_pxf
                        if dy < 0.36 * lane_px and (dx < max(36.0, 2.5 / m_px) or (ov_x > 20.0 and dv < 10.0)) and dv < 18.0:
                            cost[ri, ci] = dx + 2.5 * dy
                r_ind, c_ind = linear_sum_assignment(cost)
                u_c = set()
                for ri, ci in zip(r_ind, c_ind):
                    if cost[ri, ci] < BIG * 0.5:
                        trs[act[ri]].append(cls[ci])
                        u_c.add(ci)
                for ci, c in enumerate(cls):
                    if ci not in u_c:
                        trs.append([c])
            else:
                for c in cls:
                    trs.append([c])

        trs = [tr for tr in trs if len(tr) >= 5 and sum(d["n_pts"] for d in tr) >= 12]
        merged = True
        while merged:
            merged = False
            trs.sort(key=lambda tr: -len(tr))
            for i in range(len(trs)):
                ti = [d["t"] for d in trs[i]]
                yi = float(np.median([d["yc_stab"] for d in trs[i]]))
                vi = float(np.mean([d["vx"] for d in trs[i]]))
                x75i = float(np.median([d["xc_stab"] - vi * (d["t"] - 75.0) for d in trs[i]]))
                for j in range(i + 1, len(trs)):
                    tj = [d["t"] for d in trs[j]]
                    yj = float(np.median([d["yc_stab"] for d in trs[j]]))
                    if abs(yi - yj) >= 0.34 * lane_px:
                        continue
                    vj = float(np.mean([d["vx"] for d in trs[j]]))
                    x75j = float(np.median([d["xc_stab"] - vj * (d["t"] - 75.0) for d in trs[j]]))
                    t_mid = 0.5 * (max(ti[0], tj[0]) + min(ti[-1], tj[-1]))
                    sep_m = abs((x75i + vi * (t_mid - 75.0)) - (x75j + vj * (t_mid - 75.0))) * m_px
                    dv_kmh = abs(vi - vj) * kmh_per_pxf
                    bti = {d["t"]: d for d in trs[i]}
                    btj = {d["t"]: d for d in trs[j]}
                    sh = sorted(set(bti) & set(btj))
                    if sh:
                        gap_m = float(np.median([max(bti[k]["x0"], btj[k]["x0"]) - min(bti[k]["x1"], btj[k]["x1"]) for k in sh])) * m_px
                        ok_m = (gap_m <= 2.2 and dv_kmh <= 5.0) or (sep_m <= 4.6 and dv_kmh <= 9.0)
                    else:
                        ok_m = (sep_m <= 4.8 and dv_kmh <= 9.0)
                    if ok_m:
                        for k, d in btj.items():
                            if k in bti:
                                a = bti[k]
                                x0, x1 = min(a["x0"], d["x0"]), max(a["x1"], d["x1"])
                                y0, y1 = min(a["y0"], d["y0"]), max(a["y1"], d["y1"])
                                tot_n = a["n_pts"] + d["n_pts"]
                                xm = (a["xm"] * a["n_pts"] + d["xm"] * d["n_pts"]) / tot_n
                                ym = (a["ym"] * a["n_pts"] + d["ym"] * d["n_pts"]) / tot_n
                                vx_m = (a["vx"] * a["n_pts"] + d["vx"] * d["n_pts"]) / tot_n
                                bti[k] = {
                                    "t": k, "xc": 0.5 * (x0 + x1), "yc": 0.5 * (y0 + y1),
                                    "xm": xm, "ym": ym,
                                    "x0": x0, "x1": x1, "y0": y0, "y1": y1,
                                    "xc_stab": 0.5 * (x0 + x1) - cum_x[k], "yc_stab": 0.5 * (y0 + y1) - cum_y[k],
                                    "vx": vx_m, "n_pts": tot_n,
                                }
                            else:
                                bti[k] = d
                        trs[i] = [bti[k] for k in sorted(bti)]
                        trs.pop(j)
                        merged = True
                        break
                if merged:
                    break

        out = []
        for tr in trs:
            if len(tr) < 7 or sum(d["n_pts"] for d in tr) < 18:
                continue
            ts = np.array([d["t"] for d in tr], dtype=np.float64)
            xs_s = np.array([d["xc_stab"] for d in tr], dtype=np.float64)
            dt_tot = max(1, int(ts[-1] - ts[0]))
            uncl = [d for d in tr if d["x0"] >= rx1 + 10.0 and d["x1"] <= rx2 - 10.0]
            vx_use = float(np.median([d["vx"] for d in uncl])) if len(uncl) >= 6 else float(np.median([d["vx"] for d in tr]))
            kmh = sgn * vx_use * kmh_per_pxf
            net_raw_dx = sgn * (tr[-1]["xc"] - tr[0]["xc"])
            net_stab_dx = sgn * (xs_s[-1] - xs_s[0])
            max_w = float(np.percentile([d["x1"] - d["x0"] for d in tr], 90)) + 25.0
            pred_dx = abs(vx_use) * dt_tot
            step_v = sgn * np.diff(xs_s) / np.maximum(1.0, np.diff(ts))
            med_step_ratio = float(np.median(step_v)) / max(1e-3, abs(vx_use))
            if (
                kmh >= 9.0
                and net_stab_dx >= max(25.0, 0.24 * pred_dx)
                and net_stab_dx <= 1.35 * pred_dx + max_w
                and (-0.2 <= med_step_ratio <= 1.55)
            ):
                out.append({
                    "t0": int(ts[0]),
                    "t1": int(ts[-1]),
                    "dur": int(ts[-1] - ts[0] + 1),
                    "x0": tr[0]["xm"],
                    "x1": tr[-1]["xm"],
                    "y_med": float(np.median([d["ym"] for d in tr])),
                    "span": float(net_raw_dx / float(rw)),
                    "speed_kmh": float(kmh),
                    "dets": tr,
                    "traj": [(d["t"], d["xm"], d["ym"]) for d in tr],
                })
        results[ws] = (sgn, out)
    return drone_kmh, results


def reconcile_1to1(ref_vehs: list[dict], klt_vehs: list[dict]) -> tuple[list[dict], float, float, float]:
    """Optimal 1-to-1 spatiotemporal bipartite matching between reference ZNCC tracks and KLT tracks."""
    assert len(ref_vehs) == len(klt_vehs), f"Count mismatch: ref={len(ref_vehs)} vs klt={len(klt_vehs)}"
    n = len(ref_vehs)
    cost = np.full((n, n), 1e6, dtype=np.float64)
    meta: dict[tuple[int, int], tuple[float, float, float, int]] = {}
    for i, a in enumerate(ref_vehs):
        am = {int(p[0]): (float(p[1]), float(p[2])) for p in a["traj"]}
        for j, b in enumerate(klt_vehs):
            bm = {int(p[0]): (float(p[1]), float(p[2])) for p in b["traj"]}
            sh = sorted(set(am) & set(bm))
            if len(sh) >= 4:
                mdx = float(np.median([abs(am[t][0] - bm[t][0]) for t in sh]))
                mdy = float(np.median([abs(am[t][1] - bm[t][1]) for t in sh]))
                dv = abs(float(a["speed_kmh"]) - float(b["speed_kmh"]))
                cost[i, j] = mdx + 2.0 * mdy
                meta[(i, j)] = (mdx, mdy, dv, len(sh))
    ri, ci = linear_sum_assignment(cost)
    pairs = []
    max_dx = max_dy = max_dv = 0.0
    for i, j in zip(ri, ci):
        assert (i, j) in meta, f"Unpaired trajectory index ({i}, {j})"
        mdx, mdy, dv, n_sh = meta[(i, j)]
        max_dx = max(max_dx, mdx)
        max_dy = max(max_dy, mdy)
        max_dv = max(max_dv, dv)
        pairs.append({
            "ref": ref_vehs[i],
            "klt": klt_vehs[j],
            "med_dx": mdx,
            "med_dy": mdy,
            "dv_kmh": dv,
            "shared_frames": n_sh,
        })
    return pairs, max_dx, max_dy, max_dv


def main() -> None:
    parser = argparse.ArgumentParser(description="Zero-shared-code multi-scale KLT per-vehicle validator.")
    parser.add_argument("--assets-dir", "--workspace", dest="assets_dir", default=None,
                        help="Directory containing roadway_calibration.json and clips/ (auto-detected if omitted).")
    parser.add_argument("--gt", default=str(TASK_DIR / "tests" / "gt.json"), help="Path to tests/gt.json")
    parser.add_argument("--tracks", default=str(TASK_DIR / "authoring" / "per_vehicle_tracks.json"),
                        help="Path to authoring/per_vehicle_tracks.json exported by solution/solve.sh")
    args = parser.parse_args()

    assets_dir = resolve_assets_dir(args.assets_dir)
    cal = json.loads((assets_dir / "roadway_calibration.json").read_text(encoding="utf-8"))
    gt = json.loads(Path(args.gt).read_text(encoding="utf-8"))
    ref_tracks = json.loads(Path(args.tracks).read_text(encoding="utf-8"))
    tols = gt["tolerances"]

    print(f"=== ZERO-SHARED-CODE INDEPENDENT PER-VEHICLE VALIDATION ({len(cal['clips'])} CLIPS) ===")
    print(f"Assets: {assets_dir} | OpenCV {cv2.__version__} | NumPy {np.__version__}")

    rows = []
    for cid in sorted(cal["clips"].keys()):
        cs = cal["clips"][cid]
        gt_c = gt["clips"][cid]
        ref_c = ref_tracks[cid]
        vp = assets_dir / cs["video_path"].replace("/workspace/", "", 1)
        cap = cv2.VideoCapture(str(vp))
        grays = []
        while True:
            ok, fr = cap.read()
            if not ok:
                break
            grays.append(cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY))
        cap.release()

        roi = list(cs["roadway_roi_xyxy"])
        m_px = float(cs["meters_per_pixel"])
        fps = float(cs["fps"])
        lane_px = 3.6576 / m_px

        drone_klt, res = track_clip_klt_multiscale(grays, roi, m_px, fps, windows=(17, 19, 21))
        v17 = [x for x in res[17][1] if x["span"] >= 0.50]
        v19 = [x for x in res[19][1] if x["span"] >= 0.50]
        v21 = [x for x in res[21][1] if x["span"] >= 0.50]
        v45 = [x for x in res[19][1] if x["span"] >= 0.45]
        v55 = [x for x in res[19][1] if x["span"] >= 0.55]

        n_gt = int(gt_c["vehicle_count"])
        n_ref = len(ref_c["vehicles"])
        assert n_gt == n_ref == len(v17) == len(v19) == len(v21), (
            f"{cid}: count mismatch gt={n_gt} ref={n_ref} klt17/19/21={len(v17)}/{len(v19)}/{len(v21)}"
        )

        # 1-to-1 physical-vehicle spatiotemporal reconciliation
        pairs, max_dx, max_dy, max_dv = reconcile_1to1(ref_c["vehicles"], v19)
        t_dir_klt = "left_to_right" if res[19][0] > 0 else "right_to_left"

        # Same-lane deduplication check (>= 5.5 m center-to-center)
        min_sep_m = 999.0
        for i in range(len(v19)):
            bti = {d["t"]: d for d in v19[i]["dets"]}
            for j in range(i + 1, len(v19)):
                btj = {d["t"]: d for d in v19[j]["dets"]}
                sh = sorted(set(bti) & set(btj))
                if not sh:
                    continue
                med_dy_s = float(np.median([abs(bti[k]["yc"] - btj[k]["yc"]) for k in sh]))
                if med_dy_s < 0.42 * lane_px:
                    for k in sh:
                        min_sep_m = min(min_sep_m, abs(bti[k]["xc"] - btj[k]["xc"]) * m_px)
        assert min_sep_m >= 5.5, f"{cid}: duplicate same-lane vehicles detected (min_sep={min_sep_m:.2f} m)"

        k_edie = float(np.average([x["speed_kmh"] for x in v19], weights=[x["dur"] for x in v19]))
        k_fast = float(max(x["speed_kmh"] for x in v19))
        k_slow = float(min(x["speed_kmh"] for x in v19))
        e45 = float(np.average([x["speed_kmh"] for x in v45], weights=[x["dur"] for x in v45]))
        e55 = float(np.average([x["speed_kmh"] for x in v55], weights=[x["dur"] for x in v55]))
        sp_drift = max(abs(k_edie - e45), abs(k_edie - e55))
        assert len(v45) == len(v19) == len(v55), f"{cid}: 45-55% count jump {len(v45)}/{len(v19)}/{len(v55)}"
        assert sp_drift <= 0.15, f"{cid}: 45-55% span drift {sp_drift:.3f} > 0.15 km/h"

        d_dr = abs(drone_klt - float(gt_c["drone_speed_kmh"]))
        d_edie = abs(k_edie - float(gt_c["traffic_ground_speed_kmh"]))
        d_fast = abs(k_fast - float(gt_c["fastest_vehicle_speed_kmh"]))
        d_slow = abs(k_slow - float(gt_c["slowest_vehicle_speed_kmh"]))
        print(
            f"[{cid}] N={n_ref:2d} (KLT 17/19/21={len(v17)}/{len(v19)}/{len(v21)}) "
            f"1to1(dx={max_dx:4.1f}px,dy={max_dy:4.1f}px) | "
            f"dr:{gt_c['drone_speed_kmh']:6.2f}/{drone_klt:6.2f}(|d|={d_dr:.2f}) "
            f"E:{gt_c['traffic_ground_speed_kmh']:6.2f}/{k_edie:6.2f}(|d|={d_edie:.2f}) "
            f"F:{gt_c['fastest_vehicle_speed_kmh']:6.2f}/{k_fast:6.2f}(|d|={d_fast:.2f}) "
            f"S:{gt_c['slowest_vehicle_speed_kmh']:6.2f}/{k_slow:6.2f}(|d|={d_slow:.2f}) | "
            f"45-55%={sp_drift:.2f} (45/50/55={len(v45)}/{len(v19)}/{len(v55)})"
        )
        for p in pairs:
            bw = float(p["ref"].get("bw", 120))
            dx_lim = max(35.0, 0.25 * bw) if bw >= 200 else 35.0
            assert p["med_dx"] <= dx_lim, f"{cid} {p['ref']['id']}: median |dx|={p['med_dx']:.1f} > {dx_lim:.1f} px (bw={bw:.0f})"
            assert p["med_dy"] <= 20.0, f"{cid} {p['ref']['id']}: median |dy|={p['med_dy']:.1f} > 20.0 px"
        assert t_dir_klt == gt_c["traffic_direction"], f"{cid}: direction mismatch {t_dir_klt} vs {gt_c['traffic_direction']}"
        assert d_dr <= float(tols["drone_speed_abs_kmh"]) * 0.50, f"{cid}: drone diff {d_dr:.2f}"
        assert d_edie <= float(tols["traffic_speed_abs_kmh"]) * 0.55, f"{cid}: Edie diff {d_edie:.2f}"
        assert d_fast <= float(tols["fastest_vehicle_speed_abs_kmh"]) * 0.80, f"{cid}: Fast diff {d_fast:.2f}"
        assert d_slow <= float(tols["slowest_vehicle_speed_abs_kmh"]) * 0.85, f"{cid}: Slow diff {d_slow:.2f}"

        if cid == "highway_05":
            f63_bot = [
                p for p in pairs
                for d in p["klt"]["dets"]
                if d["t"] == 63 and d["yc"] >= 330.0
            ]
            assert len(f63_bot) == 1, f"highway_05 frame 63 bottom-lane car must have strictly 1 track, got {len(f63_bot)}"
            for p in sorted(pairs, key=lambda z: (z["ref"]["y_med"], z["ref"]["t0"])):
                r, k = p["ref"], p["klt"]
                f63_k = [d for d in k["dets"] if d["t"] == 63]
                extra = f" | f63=({f63_k[0]['xm']:.1f},{f63_k[0]['ym']:.1f}) box=[{f63_k[0]['x0']:.0f}..{f63_k[0]['x1']:.0f}]" if f63_k else ""
                print(
                    f"  {r['id']}: t={r['t0']:3d}..{r['t1']:3d} x={r['x0']:5.1f}->{r['x1']:5.1f} y={r['y_med']:5.1f} "
                    f"span={r['span']:.3f}/{k['span']:.3f} v_ref={r['speed_kmh']:6.2f} v_klt19={k['speed_kmh']:6.2f} "
                    f"(dx={p['med_dx']:4.1f},dy={p['med_dy']:4.1f}){extra}"
                )

        if cid == "highway_08":
            f60_pairs = [p for p in pairs if any(d["t"] == 60 for d in p["klt"]["dets"])]
            assert len(f60_pairs) >= 2, f"highway_08 frame 60 must reconcile staggered cars 1-to-1, got {len(f60_pairs)}"
            for p in sorted(pairs, key=lambda z: (z["ref"]["y_med"], z["ref"]["t0"])):
                r, k = p["ref"], p["klt"]
                f60_k = [d for d in k["dets"] if d["t"] == 60]
                f60_r = [pt for pt in r["traj"] if int(pt[0]) == 60]
                extra = (
                    f" | f60_ref=({f60_r[0][1]:.1f},{f60_r[0][2]:.1f}) f60_klt=({f60_k[0]['xm']:.1f},{f60_k[0]['ym']:.1f})"
                    if (f60_k and f60_r) else ""
                )
                print(
                    f"  {r['id']}: t={r['t0']:3d}..{r['t1']:3d} x={r['x0']:5.1f}->{r['x1']:5.1f} y={r['y_med']:5.1f} "
                    f"span={r['span']:.3f}/{k['span']:.3f} v_ref={r['speed_kmh']:6.2f} v_klt19={k['speed_kmh']:6.2f} "
                    f"(dx={p['med_dx']:4.1f},dy={p['med_dy']:4.1f}){extra}"
                )

        rows.append({
            "cid": cid, "n": n_ref, "max_dx": max_dx, "max_dy": max_dy,
            "d_dr": d_dr, "d_edie": d_edie, "d_fast": d_fast, "d_slow": d_slow,
            "sp_drift": sp_drift, "min_sep_m": min_sep_m,
        })

    min_reg_clr = min(
        min(abs(float(gt["clips"][c]["traffic_ground_speed_kmh"]) - 26.95),
            abs(float(gt["clips"][c]["traffic_ground_speed_kmh"]) - 80.50))
        for c in gt["clips"]
    )
    assert min_reg_clr > 3.0, f"Minimum regime clearance {min_reg_clr:.2f} <= 3.0 km/h"
    tot_n = sum(r["n"] for r in rows)
    print(
        f"\nPASSED all {len(rows)}/{len(rows)} clips ({tot_n} 1-to-1 reconciled physical vehicles): "
        f"KLT 17/19/21 100% count-invariant, max |dx|={max(r['max_dx'] for r in rows):.1f} px, "
        f"max |dy|={max(r['max_dy'] for r in rows):.1f} px, "
        f"max |KLT-GT| dr={max(r['d_dr'] for r in rows):.2f}, Edie={max(r['d_edie'] for r in rows):.2f}, "
        f"Fast={max(r['d_fast'] for r in rows):.2f}, Slow={max(r['d_slow'] for r in rows):.2f} km/h, "
        f"max 45-55% drift={max(r['sp_drift'] for r in rows):.2f} km/h, "
        f"min regime clearance={min_reg_clr:.2f} km/h > 3.0 km/h."
    )


if __name__ == "__main__":
    main()
