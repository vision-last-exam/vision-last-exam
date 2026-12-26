#!/usr/bin/env bash
set -euo pipefail

workspace="${VLE_WORKSPACE_DIR:-/workspace}"
py_bin="${VLE_PYTHON:-python3}"

"$py_bin" - "$workspace" <<'PYEOF'
import sys, json, math
from pathlib import Path
import cv2
import numpy as np

workspace = Path(sys.argv[1])
meta = json.loads((workspace / "frame0_landmarks.json").read_text(encoding="utf-8"))
mm_px = float(meta["pixel_spacing_mm"])
n_disks = int(meta["simpson_num_disks"])


def load_gray_frames(video_path: Path) -> np.ndarray:
    cap = cv2.VideoCapture(str(video_path))
    frames = []
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        frames.append(cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY))
    cap.release()
    if not frames:
        raise RuntimeError(f"Failed to decode frames from {video_path}")
    return np.stack(frames, axis=0)


def track_contour_ste(frames: np.ndarray, poly0: np.ndarray) -> np.ndarray:
    t_len, h, w = frames.shape
    pts = poly0.copy().astype(np.float32)
    lk_params = dict(
        winSize=(31, 31),
        maxLevel=3,
        criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 30, 0.01),
    )
    for t in range(t_len - 1):
        g0 = frames[t]
        g1 = frames[t + 1]
        p_in = pts.reshape(-1, 1, 2)
        p_fwd, st1, _ = cv2.calcOpticalFlowPyrLK(g0, g1, p_in, None, **lk_params)
        p_bwd, st2, _ = cv2.calcOpticalFlowPyrLK(g1, g0, p_fwd, None, **lk_params)
        fb_err = np.linalg.norm((p_in - p_bwd).reshape(-1, 2), axis=1)
        disp_lk = (p_fwd - p_in).reshape(-1, 2)

        flow = cv2.calcOpticalFlowFarneback(
            cv2.GaussianBlur(g0, (5, 5), 1.0),
            cv2.GaussianBlur(g1, (5, 5), 1.0),
            None,
            0.5,
            3,
            27,
            4,
            7,
            1.5,
            0,
        )
        px = np.clip(np.round(pts[:, 0]).astype(int), 0, w - 1)
        py = np.clip(np.round(pts[:, 1]).astype(int), 0, h - 1)
        disp_fb = flow[py, px]

        good = (st1.ravel() == 1) & (st2.ravel() == 1) & (fb_err < 2.5)
        disp = np.where(good[:, None], 0.7 * disp_lk + 0.3 * disp_fb, disp_fb)
        for _ in range(2):
            disp = 0.25 * np.roll(disp, -1, axis=0) + 0.50 * disp + 0.25 * np.roll(disp, 1, axis=0)
        pts = pts + disp
        pts[:, 0] = np.clip(pts[:, 0], 1, w - 2)
        pts[:, 1] = np.clip(pts[:, 1], 1, h - 2)
    return pts.astype(np.float64)


def simpson_disks(poly: np.ndarray, h: int, w: int):
    mask = np.zeros((h, w), dtype=np.uint8)
    cv2.fillPoly(mask, [np.round(poly).astype(np.int32)], 1)
    ys, xs = np.nonzero(mask)
    pts = np.column_stack([xs * mm_px, ys * mm_px])
    apex = pts[np.argmin(pts[:, 1])]
    base = pts[pts[:, 1] >= np.percentile(pts[:, 1], 90)].mean(axis=0)
    ax = base - apex
    length = max(float(np.linalg.norm(ax)), 1e-3)
    u = (pts - apex) @ (ax / length)
    l_eff = max(float(u.max()), 1e-3)
    dl = l_eff / n_disks
    edges = np.linspace(0.0, l_eff, n_disks + 1)
    diams = np.array([
        ((u >= edges[k]) & (u < edges[k + 1])).sum() * (mm_px ** 2) / dl
        for k in range(n_disks)
    ])
    return l_eff, diams


def biplane_vol(p4: np.ndarray, p2: np.ndarray, h: int, w: int) -> float:
    l4, a = simpson_disks(p4, h, w)
    l2, b = simpson_disks(p2, h, w)
    return float((math.pi / 4.0) * np.sum(a * b) * (max(l4, l2) / n_disks) / 1000.0)


def resolve_video_path(declared: str) -> Path:
    rel = declared[len("/workspace/"):] if declared.startswith("/workspace/") else declared
    return workspace / rel


cases_out = {}
for cid in sorted(meta["cases"].keys()):
    cspec = meta["cases"][cid]
    fr4 = load_gray_frames(resolve_video_path(cspec["video_4ch"]))
    fr2 = load_gray_frames(resolve_video_path(cspec["video_2ch"]))
    h, w = fr4.shape[1], fr4.shape[2]

    p4_0 = np.array(cspec["frame0_endocardium_4ch_xy"], dtype=np.float64)
    p2_0 = np.array(cspec["frame0_endocardium_2ch_xy"], dtype=np.float64)
    p4_T = track_contour_ste(fr4, p4_0)
    p2_T = track_contour_ste(fr2, p2_0)

    area = lambda p: float(cv2.contourArea(p.astype(np.float32)))
    ph4 = "systolic" if area(p4_0) > area(p4_T) else "diastolic"
    ph2 = "systolic" if area(p2_0) > area(p2_T) else "diastolic"

    p4_ed, p4_es = (p4_0, p4_T) if ph4 == "systolic" else (p4_T, p4_0)
    p2_ed, p2_es = (p2_0, p2_T) if ph2 == "systolic" else (p2_T, p2_0)

    edv = biplane_vol(p4_ed, p2_ed, h, w)
    esv = biplane_vol(p4_es, p2_es, h, w)
    lvef = 100.0 * (edv - esv) / edv
    if lvef < 40.0:
        cat = "reduced"
    elif lvef < 50.0:
        cat = "mildly_reduced"
    else:
        cat = "preserved"

    cases_out[cid] = {
        "phase_4ch": ph4,
        "phase_2ch": ph2,
        "edv_ml": round(edv, 2),
        "esv_ml": round(esv, 2),
        "lvef_pct": round(lvef, 2),
        "ef_category": cat,
    }

order = [cid for cid, _ in sorted(cases_out.items(), key=lambda kv: kv[1]["lvef_pct"])]
answer = {"cases": cases_out, "ascending_lvef_order": order}
(workspace / "answer.json").write_text(json.dumps(answer, indent=2) + "\n", encoding="utf-8")
PYEOF
