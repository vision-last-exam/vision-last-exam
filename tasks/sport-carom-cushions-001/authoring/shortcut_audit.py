#!/usr/bin/env python3
"""Exhaustive anti-shortcut & physics-baseline audit for sport-carom-cushions-001 (v3).

Joint metric: exact ordered [C1, C2, C3] AND |c3_pos - gt_c3_pos| <= 0.05.
Runs directly on environment/assets/clip_01.mp4..clip_10.mp4 and asserts max_reward == 0.
"""
import json
import math
from collections import Counter
from pathlib import Path
import cv2
import numpy as np

TASK_DIR = Path(__file__).resolve().parent.parent
ASSETS = TASK_DIR / "environment" / "assets"
GT = json.loads((TASK_DIR / "tests" / "gt.json").read_text(encoding="utf-8"))["predictions"]
CLIPS = [f"clip_{i:02d}" for i in range(1, 11)]

# Calibrated inner cushion-nose rectangle in 592x322 coords
XL, XR, YT, YB = 25.5, 567.0, 25.5, 297.5
FW, FH = XR - XL, YB - YT
BALL_R = 5.5
C3_TOL = 0.05


def trace_3(x: float, y: float, vx: float, vy: float, ep: float = 1.0, et: float = 1.0, dtheta_deg: float = 0.0) -> tuple[list[str], float]:
    seq: list[str] = []
    cx, cy, cvx, cvy = x, y, vx, vy
    ca, sa = math.cos(math.radians(dtheta_deg)), math.sin(math.radians(dtheta_deg))
    c3_pos = 0.5
    for step in range(3):
        ts = []
        if cvx < -1e-6:
            ts.append(((BALL_R - cx) / cvx, "L"))
        if cvx > 1e-6:
            ts.append(((FW - BALL_R - cx) / cvx, "R"))
        if cvy < -1e-6:
            ts.append(((BALL_R - cy) / cvy, "T"))
        if cvy > 1e-6:
            ts.append(((FH - BALL_R - cy) / cvy, "B"))
        ts = [(t, s) for t, s in ts if t > 1e-4]
        if not ts:
            break
        tm, side = min(ts)
        cx += cvx * tm
        cy += cvy * tm
        seq.append(side)
        if step == 2:
            c3_pos = (cx / FW) if side in ("T", "B") else (cy / FH)
            c3_pos = max(0.0, min(1.0, c3_pos))
        if side in ("L", "R"):
            cvx, cvy = -cvx * ep, cvy * et
        else:
            cvy, cvx = -cvy * ep, cvx * et
        if dtheta_deg != 0.0:
            cvx, cvy = ca * cvx - sa * cvy, sa * cvx + ca * cvy
    return seq, c3_pos


def track_white_cue(mp4_path: Path) -> tuple[list[tuple[float, float]], int, float]:
    cap = cv2.VideoCapture(str(mp4_path))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    frs = []
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        frs.append(fr[int(YT):int(YB) + 1, int(XL):int(XR) + 1])
    cap.release()
    bg = np.median(np.stack(frs[::max(1, len(frs) // 10)], axis=0), axis=0).astype(np.float32)
    h, w = frs[0].shape[:2]

    cands = []
    for fr in frs:
        diff = np.abs(fr.astype(np.float32) - bg).max(axis=2)
        m = np.zeros((h, w), dtype=np.uint8)
        m[2:h - 2, 2:w - 2] = (diff[2:h - 2, 2:w - 2] > 35).astype(np.uint8)
        n, lb, st, ct = cv2.connectedComponentsWithStats(m)
        hsv = cv2.cvtColor(fr, cv2.COLOR_BGR2HSV)
        cs = []
        for i in range(1, n):
            area = st[i, cv2.CC_STAT_AREA]
            bw, bh = st[i, cv2.CC_STAT_WIDTH], st[i, cv2.CC_STAT_HEIGHT]
            if not (18 <= area <= 320 and 4 <= bw <= 28 and 4 <= bh <= 28):
                continue
            if area / max(1, bw * bh) < 0.32:
                continue
            mi = (lb == i)
            if float(np.median(hsv[:, :, 1][mi])) < 85 and float(np.median(hsv[:, :, 2][mi])) > 155:
                cs.append((float(ct[i][0]), float(ct[i][1])))
        cands.append(cs)

    tracks = []
    for fi, cs in enumerate(cands):
        used = set()
        for tr in tracks:
            gap = fi - tr["last"]
            if gap > 4 or not cs:
                continue
            lx, ly = tr["pts"][-1][1], tr["pts"][-1][2]
            bj, bd = None, 35.0 * gap
            for j, (cx, cy) in enumerate(cs):
                if j in used:
                    continue
                d = math.hypot(cx - lx, cy - ly)
                if d < bd:
                    bd, bj = d, j
            if bj is not None:
                tr["pts"].append((fi, cs[bj][0], cs[bj][1]))
                tr["last"] = fi
                used.add(bj)
        for j, (cx, cy) in enumerate(cs):
            if j not in used:
                tracks.append({"pts": [(fi, cx, cy)], "last": fi})

    def score_tr(tr):
        ps = tr["pts"]
        if len(ps) < 4:
            return (-1, 0.0)
        reaches_end = 1 if tr["last"] >= len(frs) - 4 else 0
        plen = sum(math.hypot(ps[k + 1][1] - ps[k][1], ps[k + 1][2] - ps[k][2]) for k in range(len(ps) - 1))
        return (reaches_end, plen)

    best = max(tracks, key=score_tr)
    ps = best["pts"]
    fs = np.array([p[0] for p in ps])
    xs = np.array([p[1] for p in ps])
    ys = np.array([p[2] for p in ps])
    fd = np.arange(fs[0], fs[-1] + 1)
    xi = np.interp(fd, fs, xs)
    yi = np.interp(fd, fs, ys)
    return list(zip(xi.tolist(), yi.tolist())), len(frs), fps


def fit_state(pts: list[tuple[float, float]], kwin: int) -> tuple[float, float, float, float]:
    tail = np.array(pts[-min(kwin, len(pts)):])
    tv = np.arange(len(tail), dtype=float)
    vx = float(np.polyfit(tv, tail[:, 0], 1)[0])
    vy = float(np.polyfit(tv, tail[:, 1], 1)[0])
    return float(tail[-1, 0]), float(tail[-1, 1]), vx, vy


def main() -> None:
    tracks = {}
    meta = {}
    for c in CLIPS:
        p = ASSETS / f"{c}.mp4"
        pts, nf, fps = track_white_cue(p)
        tracks[c] = pts
        meta[c] = (p.stat().st_size, nf / fps)

    results = []

    def report(name: str, preds: dict[str, tuple[list[str], float]]) -> None:
        seq_h = sum(1 for c in CLIPS if preds[c][0] == GT[c]["cushions"])
        jnt_h = sum(1 for c in CLIPS if preds[c][0] == GT[c]["cushions"] and abs(preds[c][1] - GT[c]["c3_pos"]) <= C3_TOL)
        rew = 1 if jnt_h == len(CLIPS) else 0
        results.append((name, seq_h, jnt_h, rew))
        print(f"{name:42s}: seq={seq_h:2d}/10  joint={jnt_h:2d}/10  reward={rew}")

    # 1. Zero-spin specular raycasters across tail windows
    for kw in [2, 3, 4, 5, 6, 8]:
        preds = {c: trace_3(*fit_state(tracks[c], kw), 1.0, 1.0, 0.0) for c in CLIPS}
        report(f"specular_zero_spin_tail_{kw}f", preds)

    # 2. Physical cushion restitution sweep (dtheta = 0)
    states3 = {c: fit_state(tracks[c], 3) for c in CLIPS}
    best_phys = (-1, None, {})
    for ep in np.linspace(0.70, 1.00, 13):
        for et in np.linspace(0.75, 1.05, 13):
            preds = {c: trace_3(*states3[c], float(ep), float(et), 0.0) for c in CLIPS}
            jh = sum(1 for c in CLIPS if preds[c][0] == GT[c]["cushions"] and abs(preds[c][1] - GT[c]["c3_pos"]) <= C3_TOL)
            if jh > best_phys[0]:
                best_phys = (jh, (round(float(ep), 3), round(float(et), 3)), preds)
    report(f"phys_restit_oracle{best_phys[1]}", best_phys[2])

    # 3. Unconstrained 3-param (ep, et, dtheta) in-sample oracle & LOO-CV (tail=3f)
    grid_ep = np.linspace(0.50, 1.05, 12)
    grid_et = np.linspace(0.50, 1.20, 15)
    grid_dt = [-20.0, -15.0, -10.0, -5.0, 0.0, 5.0, 10.0, 15.0, 20.0]
    params = [(float(ep), float(et), float(dt)) for ep in grid_ep for et in grid_et for dt in grid_dt]
    mat = np.zeros((len(params), len(CLIPS)), dtype=np.int8)
    for pi, (ep, et, dt) in enumerate(params):
        for ci, c in enumerate(CLIPS):
            sq, cp = trace_3(*states3[c], ep, et, dt)
            if sq == GT[c]["cushions"] and abs(cp - GT[c]["c3_pos"]) <= C3_TOL:
                mat[pi, ci] = 1
    totals = mat.sum(axis=1)
    bi = int(np.argmax(totals))
    ep_b, et_b, dt_b = params[bi]
    report(f"oracle_3param_t3({ep_b:.2f},{et_b:.2f},{dt_b:+.0f})", {c: trace_3(*states3[c], ep_b, et_b, dt_b) for c in CLIPS})

    loo_preds = {}
    for ci, c in enumerate(CLIPS):
        ti = int(np.argmax(totals - mat[:, ci]))
        loo_preds[c] = trace_3(*states3[c], *params[ti])
    report("loocv_3param_raycaster_t3", loo_preds)

    # 4. Priors (majority seq + median c3_pos) & metadata
    seq_counts = Counter(tuple(GT[c]["cushions"]) for c in CLIPS)
    maj_seq = list(seq_counts.most_common(1)[0][0])
    med_c3 = float(np.median([GT[c]["c3_pos"] for c in CLIPS]))
    report(f"majority_prior({''.join(maj_seq)},{med_c3:.2f})", {c: (maj_seq, med_c3) for c in CLIPS})

    # First-cushion + conditional mode seq + conditional mean c3_pos
    c1_pred = {c: (trace_3(*states3[c])[0][0] if trace_3(*states3[c])[0] else "T") for c in CLIPS}
    cond_preds = {}
    for c in CLIPS:
        c1 = c1_pred[c]
        opts = [GT[k] for k in CLIPS if GT[k]["cushions"][0] == c1]
        if opts:
            sq = list(Counter(tuple(o["cushions"]) for o in opts).most_common(1)[0][0])
            cp = float(np.mean([o["c3_pos"] for o in opts if o["cushions"] == sq]))
            cond_preds[c] = (sq, cp)
        else:
            cond_preds[c] = (maj_seq, med_c3)
    report("c1_raycast_plus_cond_mode_mean_c3", cond_preds)

    # Metadata rank sanity
    unique_seqs = [list(s) for s in sorted(seq_counts.keys())]
    size_order = sorted(CLIPS, key=lambda c: meta[c][0])
    dur_order = sorted(CLIPS, key=lambda c: meta[c][1])
    report("file_size_mod_seq", {c: (unique_seqs[i % len(unique_seqs)], med_c3) for i, c in enumerate(size_order)})
    report("duration_mod_seq", {c: (unique_seqs[i % len(unique_seqs)], med_c3) for i, c in enumerate(dur_order)})

    max_j = max(j for _, _, j, _ in results)
    max_rew = max(r for _, _, _, r in results)
    print(f"\nSUMMARY: {len(results)} baselines tested, max_joint={max_j}/10, max_reward={max_rew}")
    assert max_rew == 0, "A shortcut baseline achieved reward=1!"


if __name__ == "__main__":
    main()
