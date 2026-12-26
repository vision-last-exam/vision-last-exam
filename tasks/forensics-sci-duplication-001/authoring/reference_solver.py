#!/usr/bin/env python3
"""Blind unsupervised scientific duplication detector for forensics-sci-duplication-001.

Reads ONLY /workspace/cases/case_01..case_12/{panel_A,panel_B}.png (zero access to tests/gt.json):
1. Tests all 4 candidate geometric disguises T in {'rot90_cw', 'rot180', 'rot90_ccw', 'hflip'}.
2. Extracts dense SIFT features on T(panel_A) and panel_B, clusters pure 2D translation
   hypotheses (dx, dy) = pt_B - pt_{T(A)}, and supplements them with 2D FFT normalized
   cross-power phase-correlation peak hypotheses on high-pass Laplacian cell edges.
3. Explicitly extracts the exact overlapping rectangle R_A, R_B (area >= 4,000 px) for
   each candidate (T, dx, dy) and verifies pixel-level high-pass Pearson correlation:
   genuine duplicated microscopy fields exhibit r_hp > 0.80, whereas authentic disjoint
   fields stay < 0.25.
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

TRANSFORMS = ("rot90_cw", "rot180", "rot90_ccw", "hflip")


def apply_transform(img: np.ndarray, t_name: str) -> np.ndarray:
    if t_name == "rot90_cw":
        return np.rot90(img, k=-1).copy()
    if t_name == "rot180":
        return np.rot90(img, k=2).copy()
    if t_name == "rot90_ccw":
        return np.rot90(img, k=1).copy()
    if t_name == "hflip":
        return np.fliplr(img).copy()
    raise ValueError(t_name)


def inv_transform_point_512(tx: float, ty: float, t_name: str) -> tuple[float, float]:
    if t_name == "rot90_cw":
        # (tx, ty) = (511 - y, x) => x = ty, y = 511 - tx
        return ty, 511.0 - tx
    if t_name == "rot180":
        return 511.0 - tx, 511.0 - ty
    if t_name == "rot90_ccw":
        # (tx, ty) = (y, 511 - x) => x = 511 - ty, y = tx
        return 511.0 - ty, tx
    if t_name == "hflip":
        return 511.0 - tx, ty
    raise ValueError(t_name)


def overlap_slices(dx: int, dy: int, N: int = 512) -> tuple[slice, slice, slice, slice, int] | None:
    xa0, xa1 = max(0, -dx), min(N, N - dx)
    ya0, ya1 = max(0, -dy), min(N, N - dy)
    w, h = xa1 - xa0, ya1 - ya0
    if w < 18 or h < 18 or w * h < 4200:
        return None
    xb0, xb1 = xa0 + dx, xa1 + dx
    yb0, yb1 = ya0 + dy, ya1 + dy
    return slice(ya0, ya1), slice(xa0, xa1), slice(yb0, yb1), slice(xb0, xb1), w * h


def highpass(img: np.ndarray) -> np.ndarray:
    f = img.astype(np.float32)
    return f - cv2.GaussianBlur(f, (0, 0), 3.0)


def inspect_case(cdir: Path) -> dict:
    pa = np.array(Image.open(cdir / "panel_A.png").convert("L"), dtype=np.uint8)
    pb = np.array(Image.open(cdir / "panel_B.png").convert("L"), dtype=np.uint8)
    hp_b = highpass(pb)

    sift = cv2.SIFT_create(nfeatures=5000, contrastThreshold=0.012, edgeThreshold=15)
    kp_b, des_b = sift.detectAndCompute(pb, None)

    # Zero-padded 1024x1024 FFT of hp_b for linear (non-circular!) phase correlation
    fb = np.fft.rfft2(hp_b - hp_b.mean(), s=(1024, 1024))

    best_score = -1.0
    best_hit = None

    for t_name in TRANSFORMS:
        ta = apply_transform(pa, t_name)
        hp_a = highpass(ta)

        cand_shifts: set[tuple[int, int]] = set()

        # Source 1: 1024x1024 zero-padded FFT cross-power spectrum top-25 translation peaks
        fa = np.fft.rfft2(hp_a - hp_a.mean(), s=(1024, 1024))
        cps = fb * np.conj(fa)
        cps /= np.abs(cps) + 1e-6
        corr_map = np.fft.irfft2(cps, s=(1024, 1024))
        flat_top = np.argpartition(corr_map.ravel(), -30)[-30:]
        for idx in flat_top:
            ry, rx = divmod(int(idx), 1024)
            dy = ry if ry <= 512 else ry - 1024
            dx = rx if rx <= 512 else rx - 1024
            for ox in (-1, 0, 1):
                for oy in (-1, 0, 1):
                    cand_shifts.add((dx + ox, dy + oy))

        # Source 2: SIFT 2D translation histogram voting
        kp_a, des_a = sift.detectAndCompute(ta, None)
        if des_a is not None and des_b is not None and len(des_a) >= 4 and len(des_b) >= 4:
            bf = cv2.BFMatcher(cv2.NORM_L2)
            matches = bf.knnMatch(des_a, des_b, k=2)
            bins: Counter[tuple[int, int]] = Counter()
            raw_shifts: list[tuple[float, float]] = []
            for m_pair in matches:
                if len(m_pair) < 2:
                    continue
                m, n = m_pair
                if m.distance < 0.82 * n.distance:
                    ax, ay = kp_a[m.queryIdx].pt
                    bx, by = kp_b[m.trainIdx].pt
                    sdx, sdy = bx - ax, by - ay
                    raw_shifts.append((sdx, sdy))
                    bins[(int(round(sdx / 3.0)), int(round(sdy / 3.0)))] += 1
            for (bx_i, by_i), _ in bins.most_common(15):
                near_x = [sx for sx, sy in raw_shifts if abs(sx - bx_i * 3) <= 4 and abs(sy - by_i * 3) <= 4]
                near_y = [sy for sx, sy in raw_shifts if abs(sx - bx_i * 3) <= 4 and abs(sy - by_i * 3) <= 4]
                if near_x:
                    mdx, mdy = int(round(float(np.median(near_x)))), int(round(float(np.median(near_y))))
                    for ox in (-1, 0, 1):
                        for oy in (-1, 0, 1):
                            cand_shifts.add((mdx + ox, mdy + oy))

        # Verify exact overlap high-pass Pearson correlation on every candidate shift
        for dx, dy in cand_shifts:
            ov = overlap_slices(dx, dy)
            if ov is None:
                continue
            sya, sxa, syb, sxb, area = ov
            ra = hp_a[sya, sxa].ravel()
            rb = hp_b[syb, sxb].ravel()
            sa, sb = float(ra.std()), float(rb.std())
            if sa < 1.5 or sb < 1.5:
                continue
            r = float(np.dot(ra - ra.mean(), rb - rb.mean()) / (len(ra) * sa * sb + 1e-9))
            if r > best_score:
                best_score = r
                cx_ta = 0.5 * (sxa.start + sxa.stop - 1)
                cy_ta = 0.5 * (sya.start + sya.stop - 1)
                cx_b = cx_ta + dx
                cy_b = cy_ta + dy
                cx_a, cy_a = inv_transform_point_512(cx_ta, cy_ta, t_name)
                best_hit = (t_name, [round(cx_a, 2), round(cy_a, 2)], [round(cx_b, 2), round(cy_b, 2)], area)

    if best_score >= 0.72 and best_hit is not None:
        return {
            "is_duplicated": True,
            "transform_A_to_B": best_hit[0],
            "point_A": best_hit[1],
            "point_B": best_hit[2],
        }
    return {
        "is_duplicated": False,
        "transform_A_to_B": None,
        "point_A": None,
        "point_B": None,
    }


def solve_workspace(workspace: Path, out_json: Path) -> None:
    cases_dir = workspace / "cases"
    out_cases = {}
    for i in range(1, 13):
        cid = f"case_{i:02d}"
        out_cases[cid] = inspect_case(cases_dir / cid)
    out_json.write_text(json.dumps({"cases": out_cases}, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workspace", default="/workspace")
    ap.add_argument("--out", default="/workspace/answer.json")
    args = ap.parse_args()
    solve_workspace(Path(args.workspace), Path(args.out))


if __name__ == "__main__":
    main()
