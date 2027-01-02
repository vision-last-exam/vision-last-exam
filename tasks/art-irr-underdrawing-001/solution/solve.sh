#!/usr/bin/env bash
# Blind reference solver for art-irr-underdrawing-001.
# Reads ONLY /workspace/panels/, /workspace/queries/, and /workspace/reference/ (never tests/ or gt.json).
set -euo pipefail

workspace="${VLE_WORKSPACE_DIR:-/workspace}"
py_bin="${VLE_PYTHON:-python3}"

"$py_bin" - "$workspace" <<'PY'
from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

import cv2
import numpy as np

ws = Path(sys.argv[1])
panels_dir = ws / "panels"
queries_dir = ws / "queries"
out_path = ws / "answer.json"

Q_SIZE = 192
Q_RADIUS = 90.0
DOWNSAMPLE = 2.0


def struct_feat(gray: np.ndarray, sigma: float = 1.4) -> np.ndarray:
    """3-channel polarity-invariant structural descriptor: [log|grad|, log|grad| cos 2theta, log|grad| sin 2theta]."""
    g = cv2.GaussianBlur(gray.astype(np.float32), (0, 0), sigma)
    gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)
    mag = np.log1p(np.hypot(gx, gy))
    denom = gx * gx + gy * gy + 1e-6
    c2 = (gx * gx - gy * gy) / denom
    s2 = (2.0 * gx * gy) / denom
    return np.stack([mag, mag * c2, mag * s2], axis=-1)


def make_template(q_gray: np.ndarray, rot_deg: float, scale: float, mirrored: bool, ds: float) -> tuple[np.ndarray, np.ndarray]:
    rad_p = (Q_RADIUS - 3.0) / (scale * ds)
    tw = max(int(math.ceil(rad_p * 2.0)) | 1, 19)
    tc = (tw - 1) / 2.0
    ty, tx = np.mgrid[:tw, :tw].astype(np.float32) - tc
    rad = math.radians(rot_deg)
    c, s = math.cos(rad), math.sin(rad)
    qc = (Q_SIZE - 1) / 2.0
    u = scale * ds * (c * tx + s * ty)
    v = scale * ds * (-s * tx + c * ty)
    qx = qc - u if mirrored else qc + u
    qy = qc + v
    interp = cv2.INTER_AREA if scale * ds > 1.0 else cv2.INTER_LINEAR
    warped = cv2.remap(q_gray, qx, qy, interp, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    mask = (np.hypot(tx, ty) <= rad_p).astype(np.float32)
    feat = struct_feat(warped, sigma=1.1 if ds > 1.0 else 1.5)
    m3 = mask[..., None]
    wsum = float(mask.sum()) + 1e-6
    mean = (feat * m3).sum(axis=(0, 1), keepdims=True) / wsum
    f0 = (feat - mean) * m3
    norm = float(np.sqrt((f0 * f0).sum() + 1e-6))
    return f0 / norm, mask


def score_roi(roi: np.ndarray, tpl: np.ndarray, mask: np.ndarray) -> tuple[float, tuple[int, int]]:
    e_sum = cv2.matchTemplate(np.sum(roi * roi, axis=-1), mask, cv2.TM_CCORR)
    msum = float(mask.sum())
    m2 = np.zeros_like(e_sum)
    num = np.zeros_like(e_sum)
    for ch in range(roi.shape[-1]):
        cs = cv2.matchTemplate(roi[..., ch], mask, cv2.TM_CCORR)
        m2 += (cs * cs) / msum
        num += cv2.matchTemplate(roi[..., ch], tpl[..., ch], cv2.TM_CCORR)
    smap = num / np.sqrt(np.maximum(e_sum - m2, 1e-6))
    _, mv, _, ml = cv2.minMaxLoc(smap)
    return float(mv), (int(ml[0]), int(ml[1]))


def main() -> None:
    t0 = time.time()
    panel_paths = sorted(panels_dir.glob("panel_*.png"))
    query_paths = sorted(queries_dir.glob("query_*.png"))
    assert panel_paths and query_paths, "Missing panels or queries in workspace"

    p_ds: dict[str, np.ndarray] = {}
    p_full: dict[str, np.ndarray] = {}
    for pp in panel_paths:
        gray = cv2.imread(str(pp), cv2.IMREAD_GRAYSCALE)
        if gray is None:
            raise RuntimeError(f"Failed to read {pp}")
        ds_w = int(round(gray.shape[1] / DOWNSAMPLE))
        ds_h = int(round(gray.shape[0] / DOWNSAMPLE))
        g_ds = cv2.resize(gray, (ds_w, ds_h), interpolation=cv2.INTER_AREA)
        p_ds[pp.name] = struct_feat(g_ds, sigma=1.1)
        p_full[pp.name] = struct_feat(gray, sigma=1.5)

    scales = np.linspace(1.15, 1.80, 6)
    angles = np.arange(0, 360, 10, dtype=np.float32)

    # Precompute circular-mask local energy denominators on coarse downsampled panels
    coarse_denoms: dict[float, dict[str, tuple[np.ndarray, float]]] = {}
    for sc in scales:
        rad_p = (Q_RADIUS - 3.0) / (float(sc) * DOWNSAMPLE)
        tw = max(int(math.ceil(rad_p * 2.0)) | 1, 19)
        tc = (tw - 1) / 2.0
        ty, tx = np.mgrid[:tw, :tw].astype(np.float32) - tc
        mask = (np.hypot(tx, ty) <= rad_p).astype(np.float32)
        msum = float(mask.sum())
        dmap: dict[str, tuple[np.ndarray, float]] = {}
        for pname, pf in p_ds.items():
            if pf.shape[0] < tw or pf.shape[1] < tw:
                continue
            e_sum = cv2.matchTemplate(np.sum(pf * pf, axis=-1), mask, cv2.TM_CCORR)
            m2 = np.zeros_like(e_sum)
            for ch in range(pf.shape[-1]):
                cs = cv2.matchTemplate(pf[..., ch], mask, cv2.TM_CCORR)
                m2 += (cs * cs) / msum
            dmap[pname] = (np.sqrt(np.maximum(e_sum - m2, 1e-6)), tc)
        coarse_denoms[float(sc)] = dmap

    results: dict[str, dict] = {}
    for qp in query_paths:
        q_gray = cv2.imread(str(qp), cv2.IMREAD_GRAYSCALE)
        if q_gray is None:
            raise RuntimeError(f"Failed to read {qp}")

        hyps: list[tuple[float, str, float, float, float, float, bool]] = []
        for sc in scales:
            dmap = coarse_denoms[float(sc)]
            for mir in (False, True):
                for ang in angles:
                    tpl, _ = make_template(q_gray, float(ang), float(sc), mir, DOWNSAMPLE)
                    for pname, (denom, tc) in dmap.items():
                        pf = p_ds[pname]
                        num = np.zeros_like(denom)
                        for ch in range(pf.shape[-1]):
                            num += cv2.matchTemplate(pf[..., ch], tpl[..., ch], cv2.TM_CCORR)
                        smap = num / denom
                        _, mv, _, ml = cv2.minMaxLoc(smap)
                        hyps.append((
                            float(mv),
                            pname,
                            (ml[0] + tc) * DOWNSAMPLE,
                            (ml[1] + tc) * DOWNSAMPLE,
                            float(ang),
                            float(sc),
                            mir,
                        ))

        hyps.sort(key=lambda x: x[0], reverse=True)
        top: list[tuple[float, str, float, float, float, float, bool]] = []
        for h in hyps:
            if all(
                not (
                    h[1] == t[1]
                    and h[6] == t[6]
                    and math.hypot(h[2] - t[2], h[3] - t[3]) < 35.0
                    and abs(((h[4] - t[4] + 180.0) % 360.0) - 180.0) < 25.0
                )
                for t in top
            ):
                top.append(h)
            if len(top) >= 8:
                break

        best = (-1e9, "", 0.0, 0.0, 0.0, 1.0, False)
        for _, pname, cx0, cy0, ang0, sc0, mir in top:
            pf = p_full[pname]
            H_p, W_p = pf.shape[:2]
            c_best = (-1e9, cx0, cy0, ang0, sc0)
            for da in (-6.0, -3.0, 0.0, 3.0, 6.0):
                for ds_v in (-0.06, -0.03, 0.0, 0.03, 0.06):
                    sc = float(np.clip(sc0 + ds_v, 1.10, 1.85))
                    ang = (ang0 + da) % 360.0
                    tpl, mask = make_template(q_gray, ang, sc, mir, 1.0)
                    tw = tpl.shape[0]
                    rh = tw // 2
                    pad = 14
                    x1 = max(0, int(round(cx0)) - rh - pad)
                    y1 = max(0, int(round(cy0)) - rh - pad)
                    x2 = min(W_p, int(round(cx0)) + rh + pad + 1)
                    y2 = min(H_p, int(round(cy0)) + rh + pad + 1)
                    if x2 - x1 < tw or y2 - y1 < tw:
                        continue
                    mv, (mx, my) = score_roi(pf[y1:y2, x1:x2], tpl, mask)
                    if mv > c_best[0]:
                        c_best = (mv, float(x1 + mx + rh), float(y1 + my + rh), ang, sc)

            _, cx1, cy1, ang1, sc1 = c_best
            for da in (-1.5, -0.75, 0.0, 0.75, 1.5):
                for ds_v in (-0.015, 0.0, 0.015):
                    sc = float(np.clip(sc1 + ds_v, 1.10, 1.85))
                    ang = (ang1 + da) % 360.0
                    tpl, mask = make_template(q_gray, ang, sc, mir, 1.0)
                    tw = tpl.shape[0]
                    rh = tw // 2
                    pad = 5
                    x1 = max(0, int(round(cx1)) - rh - pad)
                    y1 = max(0, int(round(cy1)) - rh - pad)
                    x2 = min(W_p, int(round(cx1)) + rh + pad + 1)
                    y2 = min(H_p, int(round(cy1)) + rh + pad + 1)
                    if x2 - x1 < tw or y2 - y1 < tw:
                        continue
                    mv, (mx, my) = score_roi(pf[y1:y2, x1:x2], tpl, mask)
                    if mv > best[0]:
                        best = (mv, pname, float(x1 + mx + rh), float(y1 + my + rh), ang, sc, mir)

        results[qp.name] = {
            "panel": best[1],
            "center_x": round(best[2], 2),
            "center_y": round(best[3], 2),
            "rotation_deg": round(best[4] % 360.0, 2) % 360.0,
            "scale": round(best[5], 4),
            "mirrored": bool(best[6]),
        }

    out_path.write_text(json.dumps({"queries": results}, indent=2) + "\n", encoding="utf-8")
    print(f"Solved {len(results)} queries blindly in {time.time() - t0:.2f}s -> {out_path}")


if __name__ == "__main__":
    main()
PY
