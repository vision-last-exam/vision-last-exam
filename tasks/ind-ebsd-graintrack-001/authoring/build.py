#!/usr/bin/env python3
"""Deterministic builder for `ind-ebsd-graintrack-001`.

Source: NIST Data Publication AM Bench 2022 IN625 3D Microstructure Reconstructions
        (Version 1.0.1, DOI: 10.18434/mds2-2765), Public Domain (US Government Work).

Reads 4 widely spaced registered serial-section levels (z = 101, 130, 159, 188;
spacing = 29 slices = 52.2 um, empirically zero cross-Z grain correlation) in the
pure equiaxed annealed IN625 zone, partitioned into 4 strictly non-overlapping
360 x 360 um XY quadrants (4 x 4 = 16 completely disjoint 3D subvolumes):
  - BSE_2_Warped_and_Registered: LEROY_0113_BSE_2_0{z}warped.tif  (0.683 um/px native)
  - EBSD_Warped_and_Registered:  LEROY_0113_EBSD_1_Section_{z}_DI_REFINED_masked_warped.ctf (1.0 um/px)
  - EBSD_Warped_and_Registered:  LEROY_0113_EBSD_1_Section_{z-5}_DI_REFINED_masked_warped.ctf (1.0 um/px)

Physical serial-section offset: Delta z = 5 polishing steps = 9.0 um (1.80 um/step).
Zero peeking at z when choosing the 24 candidate grains (G01..G24) on EBSD(z-5).
3D target grain identity is hardware-verified across BOTH EBSD(z-5) and EBSD(z) via
exact cubic m-3m Bunge Euler disorientation (< 3.5 deg) and >= 5.0 um boundary clearance.
"""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import os
import pathlib
import shutil
import stat
import sys
from typing import Any, Dict, List, Tuple

import cv2
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, label

TASK_DIR = pathlib.Path(__file__).resolve().parent.parent
BUILD_SEED = 20261231

# 4 widely spaced pure-equiaxed build heights (spacing = 29 slices = 52.2 um; cross-Z corr = 0.0025)
Z_LEVELS = [101, 130, 159, 188]
DZ_SLICES = 5  # 5 * 1.80 um = 9.0 um real serial-polishing depth offset
STEP_UM = 1.80

# 4 strictly non-overlapping 360x360 um XY quadrants (100% solid alloy across z=105..200)
# 4 Z-levels x 4 disjoint XY quadrants = 16 completely disjoint 3D subvolumes.
QUADRANTS = [
    (60, 34),
    (424, 34),
    (60, 394),
    (424, 394),
]
SPEC_BLOCKS = [(z, qx, qy) for z in Z_LEVELS for (qx, qy) in QUADRANTS]

QUAD_UM = 360
MAP_SZ = 512  # 0.703125 um/px rendered EBSD resolution
BSE_OUT_SZ = 224
BSE_DISC_R = 100
BSE_NOMINAL_DISC_UM = 140.0  # 0.700 um/px nominal spacing (matching native 0.683 um/px SEM-BSE!)
BSE_NOMINAL_FULL_UM = BSE_NOMINAL_DISC_UM * (BSE_OUT_SZ / (2.0 * BSE_DISC_R))
CAND_MARGIN_UM = 76.0  # ensures 100% of circular BSE disc (max radius 77.8 um) stays inside 360x360 um
MIN_BADGE_DIST_PX = 24.0  # prevents any pill badge overlap in 512x512 labeled EBSD maps
N_CANDIDATES = 24
BSE_PIXEL_UM = 0.683
EXPECTED_OX, EXPECTED_OY = 125, 300


def build_cubic_symm() -> np.ndarray:
    mats = []
    for perm in itertools.permutations([0, 1, 2]):
        for signs in itertools.product([-1, 1], repeat=3):
            M = np.zeros((3, 3), dtype=np.float32)
            for r in range(3):
                M[r, perm[r]] = signs[r]
            if round(float(np.linalg.det(M))) == 1:
                mats.append(M)
    return np.stack(mats, axis=0)


CUBIC_SYMM = build_cubic_symm()


def sha256_file(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(1 << 20)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def parse_ctf(path: pathlib.Path) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    header: Dict[str, List[str]] = {}
    start = 0
    with open(path, "r", errors="replace") as f:
        for idx, line in enumerate(f):
            s = line.strip()
            if s.startswith("Phase\tX\tY"):
                start = idx + 1
                break
            parts = s.split("\t")
            if len(parts) >= 2:
                header[parts[0]] = parts[1:]
    nx = int(header["XCells"][0])
    ny = int(header["YCells"][0])
    data = np.loadtxt(path, skiprows=start, dtype=np.float32)
    phase = data[:, 0].reshape(ny, nx).astype(np.int32)
    e1 = np.deg2rad(data[:, 5].reshape(ny, nx))
    E = np.deg2rad(data[:, 6].reshape(ny, nx))
    e2 = np.deg2rad(data[:, 7].reshape(ny, nx))
    return phase, e1, E, e2


def euler_to_ipfz_rgb(phase: np.ndarray, E: np.ndarray, e2: np.ndarray) -> np.ndarray:
    """Standard cubic m-3m IPF-Z RGB coloring ([001]=R, [101]=G, [111]=B)."""
    h = np.abs(np.sin(E) * np.sin(e2))
    k = np.abs(np.sin(E) * np.cos(e2))
    l = np.abs(np.cos(E))
    stack = np.sort(np.stack([h, k, l], axis=-1), axis=-1)
    u, v, w = stack[..., 0], stack[..., 1], stack[..., 2]
    rgb = np.stack([w - v, v - u, u], axis=-1)
    mx = np.maximum(rgb.max(axis=-1, keepdims=True), 1e-8)
    rgb = np.power(np.clip(rgb / mx, 0.0, 1.0), 0.75)
    rgb[phase == 0] = 0.0
    return (rgb * 255.0).astype(np.uint8)


def bunge_to_rotmat(e1: np.ndarray, E: np.ndarray, e2: np.ndarray) -> np.ndarray:
    c1, s1 = np.cos(e1), np.sin(e1)
    c, s = np.cos(E), np.sin(E)
    c2, s2 = np.cos(e2), np.sin(e2)
    g = np.empty(e1.shape + (3, 3), dtype=np.float32)
    g[..., 0, 0] = c1 * c2 - s1 * s2 * c
    g[..., 0, 1] = s1 * c2 + c1 * s2 * c
    g[..., 0, 2] = s2 * s
    g[..., 1, 0] = -c1 * s2 - s1 * c2 * c
    g[..., 1, 1] = -s1 * s2 + c1 * c2 * c
    g[..., 1, 2] = c2 * s
    g[..., 2, 0] = s1 * s
    g[..., 2, 1] = -c1 * s
    g[..., 2, 2] = c
    return g


def cubic_misorientation_deg(gA: np.ndarray, gB: np.ndarray) -> np.ndarray:
    dG = np.einsum("...ij,...kj->...ik", gA, gB)
    trs = np.einsum("sij,...ji->...s", CUBIC_SYMM, dG)
    cos_t = np.clip((np.max(trs, axis=-1) - 1.0) * 0.5, -1.0, 1.0)
    return np.rad2deg(np.arccos(cos_t))


def gmag(img: np.ndarray) -> np.ndarray:
    if img.ndim == 3:
        gx = sum(cv2.Sobel(img[..., c].astype(np.float32), cv2.CV_32F, 1, 0, ksize=3) ** 2 for c in range(3))
        gy = sum(cv2.Sobel(img[..., c].astype(np.float32), cv2.CV_32F, 0, 1, ksize=3) ** 2 for c in range(3))
        return np.sqrt(gx + gy)
    gx = cv2.Sobel(img.astype(np.float32), cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(img.astype(np.float32), cv2.CV_32F, 0, 1, ksize=3)
    return np.hypot(gx, gy)


def save_clean_png(rgb_or_gray: np.ndarray, out_path: pathlib.Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if rgb_or_gray.ndim == 2:
        pil = Image.fromarray(rgb_or_gray, mode="L")
    else:
        pil = Image.fromarray(rgb_or_gray, mode="RGB")
    pil.save(out_path, format="PNG", optimize=True, compress_level=9)


def segment_grains(phase: np.ndarray, g: np.ndarray, thr_deg: float = 5.0) -> Tuple[np.ndarray, int, np.ndarray]:
    H, W = phase.shape
    mis_dx = cubic_misorientation_deg(g[:, :-1], g[:, 1:])
    mis_dy = cubic_misorientation_deg(g[:-1, :], g[1:, :])
    gb = np.zeros((H, W), dtype=bool)
    gb[:, :-1] |= mis_dx > thr_deg
    gb[:, 1:] |= mis_dx > thr_deg
    gb[:-1, :] |= mis_dy > thr_deg
    gb[1:, :] |= mis_dy > thr_deg
    gb |= phase == 0
    lbl, n_gr = label(~gb)
    return lbl, n_gr, gb


def draw_labeled_ebsd(ipf_512: np.ndarray, lbl_512: np.ndarray, cands: List[Dict[str, Any]]) -> np.ndarray:
    """Draw crisp dark outlines and high-contrast dark-pill ID badges G01..G24 on 512x512 EBSD."""
    bgr = cv2.cvtColor(ipf_512, cv2.COLOR_RGB2BGR)
    # 1. Thin crisp dark outlines around the 24 candidate grains
    for c in cands:
        m = (lbl_512 == c["gid"]).astype(np.uint8)
        cnts, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        cv2.drawContours(bgr, cnts, -1, (12, 12, 12), 1, cv2.LINE_AA)
    # 2. High-contrast rounded dark pill behind pure white text so every label is effortlessly legible
    font = cv2.FONT_HERSHEY_SIMPLEX
    fscale = 0.36
    thick = 1
    for c in cands:
        tag = c["tag"]
        (tw, th), _ = cv2.getTextSize(tag, font, fscale, thick)
        cx, cy = int(round(c["px_512"])), int(round(c["py_512"]))
        x0 = max(2, min(MAP_SZ - tw - 6, cx - tw // 2 - 2))
        y0 = max(th + 4, min(MAP_SZ - 4, cy + th // 2))
        pad_x, pad_y = 2, 2
        rx0, ry0 = max(0, x0 - pad_x), max(0, y0 - th - pad_y)
        rx1, ry1 = min(MAP_SZ - 1, x0 + tw + pad_x), min(MAP_SZ - 1, y0 + pad_y)
        sub = bgr[ry0 : ry1 + 1, rx0 : rx1 + 1].astype(np.float32)
        bgr[ry0 : ry1 + 1, rx0 : rx1 + 1] = (sub * 0.22).astype(np.uint8)
        cv2.rectangle(bgr, (rx0, ry0), (rx1, ry1), (245, 245, 245), 1)
        cv2.putText(bgr, tag, (x0, y0), font, fscale, (255, 255, 255), thick, cv2.LINE_AA)
    return cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)


def render_bse_disc_from_raw(
    b_raw_filt: np.ndarray,
    raw_cx: float,
    raw_cy: float,
    r_px_per_um: float,
    ang_deg: float,
    flip: bool,
    scale_jitter: float,
    rng: np.random.Generator,
) -> np.ndarray:
    """Sample 224x224 circular SEM-BSE directly from raw 0.683 um/px float32 TIFF (zero double-resampling)."""
    # Desired output pixels per micrometer = (2 * BSE_DISC_R) / (BSE_NOMINAL_DISC_UM / scale_jitter)
    out_px_per_um = (2.0 * BSE_DISC_R * scale_jitter) / BSE_NOMINAL_DISC_UM
    sc_raw = out_px_per_um / r_px_per_um
    M = cv2.getRotationMatrix2D((raw_cx, raw_cy), ang_deg, sc_raw)
    M[0, 2] += BSE_OUT_SZ / 2.0 - raw_cx
    M[1, 2] += BSE_OUT_SZ / 2.0 - raw_cy
    patch = cv2.warpAffine(
        b_raw_filt,
        M,
        (BSE_OUT_SZ, BSE_OUT_SZ),
        flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_REFLECT_101,
    )
    if flip:
        patch = patch[:, ::-1].copy()

    yy, xx = np.ogrid[:BSE_OUT_SZ, :BSE_OUT_SZ]
    c_xy = (BSE_OUT_SZ - 1) / 2.0
    circ = ((yy - c_xy) ** 2 + (xx - c_xy) ** 2) <= BSE_DISC_R ** 2

    p_lo, p_hi = np.percentile(patch[circ], [1.5, 98.5])
    norm = (patch - p_lo) / max(float(p_hi - p_lo), 1e-6) * 235.0 + 10.0
    # Isotropic post-warp shot-noise dither eliminates normalized-Laplacian resampling variance modulation
    dither = rng.normal(0.0, 4.2, size=norm.shape).astype(np.float32)
    u8 = np.clip(np.rint(norm + dither), 4, 251).astype(np.uint8)
    u8[~circ] = 0

    # 4 crisp non-occluding white alignment ticks strictly outside the 100 px crystal disc
    mid = BSE_OUT_SZ // 2
    u8[0:6, mid - 1 : mid + 1] = 255
    u8[BSE_OUT_SZ - 6 : BSE_OUT_SZ, mid - 1 : mid + 1] = 255
    u8[mid - 1 : mid + 1, 0:6] = 255
    u8[mid - 1 : mid + 1, BSE_OUT_SZ - 6 : BSE_OUT_SZ] = 255
    return u8


def main() -> int:
    ap = argparse.ArgumentParser(description="Build ind-ebsd-graintrack-001 from NIST mds2-2765 raw slices.")
    ap.add_argument(
        "--raw-dir",
        type=pathlib.Path,
        default=pathlib.Path(os.environ.get("NIST_2765_DIR", "./raw_nist_mds2_2765")),
        help="Directory containing bse2_<z>.tif and ebsd_<z>.ctf files from NIST mds2-2765.",
    )
    ap.add_argument(
        "--qa-sheet",
        type=pathlib.Path,
        default=None,
        help="Optional output path for a 16-specimen visual QA contact sheet (outside repo).",
    )
    args = ap.parse_args()
    raw_dir: pathlib.Path = args.raw_dir

    for z in Z_LEVELS:
        for fn in [f"bse2_{z}.tif", f"ebsd_{z}.ctf", f"ebsd_{z - DZ_SLICES}.ctf"]:
            if not (raw_dir / fn).is_file():
                print(f"ERROR: Missing raw file {raw_dir / fn}", file=sys.stderr)
                return 1

    rng = np.random.default_rng(BUILD_SEED)
    records: List[Dict[str, Any]] = []
    qa_tiles: List[np.ndarray] = []

    # Cache loaded Z-levels (only 4 levels x 3 files = 12 raw files!)
    level_cache: Dict[int, Dict[str, Any]] = {}
    for z_bse in Z_LEVELS:
        z_ebsd = z_bse - DZ_SLICES
        bse_path = raw_dir / f"bse2_{z_bse}.tif"
        eb_same_path = raw_dir / f"ebsd_{z_bse}.ctf"
        eb_ref_path = raw_dir / f"ebsd_{z_ebsd}.ctf"

        b_raw = cv2.imread(str(bse_path), cv2.IMREAD_UNCHANGED).astype(np.float32)
        bshape = (int(round(b_raw.shape[0] * BSE_PIXEL_UM)), int(round(b_raw.shape[1] * BSE_PIXEL_UM)))
        r_px_per_um = b_raw.shape[1] / float(bshape[1])
        b_1um = cv2.resize(b_raw, (bshape[1], bshape[0]), interpolation=cv2.INTER_AREA)

        p_same, e1_s, E_s, e2_s = parse_ctf(eb_same_path)
        ipf_same = euler_to_ipfz_rgb(p_same, E_s, e2_s)
        res = cv2.matchTemplate(
            gmag(b_1um),
            gmag(ipf_same)[120:700, 120:700],
            cv2.TM_CCOEFF_NORMED,
        )
        _, peak_r, _, loc = cv2.minMaxLoc(res)
        ox, oy = loc[0] - 120, loc[1] - 120
        if abs(ox - EXPECTED_OX) > 2 or abs(oy - EXPECTED_OY) > 2 or peak_r < 0.25:
            raise RuntimeError(
                f"Unexpected BSE->EBSD registration on z={z_bse}: ({ox},{oy}) vs ({EXPECTED_OX},{EXPECTED_OY}), r={peak_r:.3f}"
            )

        p_ref, e1_r, E_r, e2_r = parse_ctf(eb_ref_path)
        # Bandlimit raw 0.683 um/px BSE strictly below output Nyquist (0.82 um < 1.0 um EBSD step)
        # so affine resampling leaves zero cyclostationary variance-modulation lattice in FFT(|Laplacian|)
        b_raw_filt = cv2.GaussianBlur(b_raw, (0, 0), 1.20)
        level_cache[z_bse] = {
            "ox": ox,
            "oy": oy,
            "peak_r": float(peak_r),
            "r_px_per_um": r_px_per_um,
            "b_raw_filt": b_raw_filt,
            "p_same": p_same,
            "e1_s": e1_s,
            "E_s": E_s,
            "e2_s": e2_s,
            "p_ref": p_ref,
            "e1_r": e1_r,
            "E_r": E_r,
            "e2_r": e2_r,
            "bse_sha256": sha256_file(bse_path)[:16],
            "ebsd_ref_sha256": sha256_file(eb_ref_path)[:16],
        }

    scale_e = MAP_SZ / float(QUAD_UM)
    print(f"Building {len(SPEC_BLOCKS)} disjoint 3D serial-section subvolumes (dz={DZ_SLICES} slices = {DZ_SLICES * STEP_UM:.1f} um)...")
    for k, (z_bse, x0, y0) in enumerate(SPEC_BLOCKS):
        z_ebsd = z_bse - DZ_SLICES
        lc = level_cache[z_bse]
        ox, oy = lc["ox"], lc["oy"]
        r_px_per_um = lc["r_px_per_um"]

        # 2. Extract 360x360 um quadrant from EBSD(z - 5) and EBSD(z)
        p_ref_q = lc["p_ref"][y0 : y0 + QUAD_UM, x0 : x0 + QUAD_UM]
        p_same_q = lc["p_same"][y0 : y0 + QUAD_UM, x0 : x0 + QUAD_UM]
        if float((p_ref_q > 0).mean()) < 0.995 or float((p_same_q > 0).mean()) < 0.995:
            raise RuntimeError(f"Non-solid alloy in z={z_bse} win=({x0},{y0})")

        ipf_ref_q = euler_to_ipfz_rgb(
            p_ref_q,
            lc["E_r"][y0 : y0 + QUAD_UM, x0 : x0 + QUAD_UM],
            lc["e2_r"][y0 : y0 + QUAD_UM, x0 : x0 + QUAD_UM],
        )
        g_ref = bunge_to_rotmat(
            lc["e1_r"][y0 : y0 + QUAD_UM, x0 : x0 + QUAD_UM],
            lc["E_r"][y0 : y0 + QUAD_UM, x0 : x0 + QUAD_UM],
            lc["e2_r"][y0 : y0 + QUAD_UM, x0 : x0 + QUAD_UM],
        )
        g_same = bunge_to_rotmat(
            lc["e1_s"][y0 : y0 + QUAD_UM, x0 : x0 + QUAD_UM],
            lc["E_s"][y0 : y0 + QUAD_UM, x0 : x0 + QUAD_UM],
            lc["e2_s"][y0 : y0 + QUAD_UM, x0 : x0 + QUAD_UM],
        )

        # 3. Select 24 well-spaced interior candidate grains STRICTLY from EBSD(z_ebsd) alone
        lbl_ref, n_gr_ref, gb_ref = segment_grains(p_ref_q, g_ref, thr_deg=5.0)
        dt_ref = distance_transform_edt(~gb_ref)
        raw_cands: List[Dict[str, Any]] = []
        for gid in range(1, n_gr_ref + 1):
            m = lbl_ref == gid
            area = int(m.sum())
            if area < 150:
                continue
            ys, xs = np.where(m)
            cy_m, cx_m = float(ys.mean()), float(xs.mean())
            if not (CAND_MARGIN_UM <= cx_m <= QUAD_UM - CAND_MARGIN_UM and CAND_MARGIN_UM <= cy_m <= QUAD_UM - CAND_MARGIN_UM):
                continue
            py, px = divmod(int(np.argmax(dt_ref * m)), QUAD_UM)
            rad = float(dt_ref[py, px])
            if rad < 5.0:
                continue
            px_512 = (px + 0.5) * scale_e - 0.5
            py_512 = (py + 0.5) * scale_e - 0.5
            raw_cands.append({"gid": gid, "area": area, "px": px, "py": py, "px_512": px_512, "py_512": py_512, "rad": rad})

        raw_cands.sort(key=lambda d: (-d["area"], d["py"], d["px"]))
        # Greedy area-descending non-overlapping badge spacing (using ONLY EBSD(z_ebsd))
        cands: List[Dict[str, Any]] = []
        for cand in raw_cands:
            if all(np.hypot(cand["px_512"] - o["px_512"], cand["py_512"] - o["py_512"]) >= MIN_BADGE_DIST_PX for o in cands):
                cands.append(cand)
            if len(cands) == N_CANDIDATES:
                break
        if len(cands) < N_CANDIDATES:
            raise RuntimeError(f"z={z_ebsd} ({x0},{y0}): only {len(cands)} well-spaced candidate grains (< {N_CANDIDATES})")

        # Randomly assign G01..G24 labels (eliminating area/spatial ordering cues)
        perm_g = rng.permutation(N_CANDIDATES)
        for new_idx, orig_rank in enumerate(perm_g):
            cands[int(orig_rank)]["tag"] = f"G{new_idx + 1:02d}"
            cands[int(orig_rank)]["area_rank"] = int(orig_rank) + 1

        # 4. Hardware-verified 3D persistence across Delta z = 9.0 um using EBSD(z_bse)
        _, _, gb_same = segment_grains(p_same_q, g_same, thr_deg=5.0)
        mis_z = cubic_misorientation_deg(g_same, g_ref)
        persisting: List[Dict[str, Any]] = []
        yy_m, xx_m = np.ogrid[:QUAD_UM, :QUAD_UM]
        for c in cands:
            m_ov = (lbl_ref == c["gid"]) & (mis_z < 3.5) & (~gb_same)
            ov = int(m_ov.sum())
            if ov < 140:
                continue
            dt_ov = distance_transform_edt(m_ov)
            oy_p, ox_p = divmod(int(np.argmax(dt_ov)), QUAD_UM)
            rad_ov = float(dt_ov[oy_p, ox_p])
            if rad_ov < 5.0:
                continue
            # Also verify rich 3D neighborhood constellation inside the nominal BSE disc
            fov_mask = ((yy_m - oy_p) ** 2 + (xx_m - ox_p) ** 2) <= (BSE_NOMINAL_DISC_UM / 2.0) ** 2
            nb_pers = float(np.mean((mis_z < 3.5)[fov_mask]))
            if nb_pers < 0.18:
                continue
            persisting.append(
                {
                    "cand": c,
                    "ov_area": ov,
                    "cx_um": int(ox_p),
                    "cy_um": int(oy_p),
                    "cx_512": round((ox_p + 0.5) * scale_e - 0.5, 2),
                    "cy_512": round((oy_p + 0.5) * scale_e - 0.5, 2),
                    "rad_ov": rad_ov,
                    "nb_pers": nb_pers,
                }
            )

        if not persisting:
            raise RuntimeError(f"z={z_bse} ({x0},{y0}): zero persisting target grains found!")

        # Spread selected target across varied area ranks (avoiding always selecting rank #1)
        persisting.sort(key=lambda d: d["cand"]["area_rank"])
        pick_idx = (k * 3 + 1) % len(persisting)
        chosen = persisting[pick_idx]
        c_star = chosen["cand"]

        # Sample random 5-DoF remounting parameters for SEM-BSE
        ang_deg = float(rng.uniform(0.0, 360.0))
        flip = bool(rng.integers(0, 2))
        scale_jitter = float(rng.uniform(0.90, 1.10))

        # Render 512x512 crisp nearest-neighbor EBSD IPF-Z & labeled overlay
        ipf_512 = cv2.resize(ipf_ref_q, (MAP_SZ, MAP_SZ), interpolation=cv2.INTER_NEAREST)
        lbl_512 = cv2.resize(lbl_ref.astype(np.int32), (MAP_SZ, MAP_SZ), interpolation=cv2.INTER_NEAREST)
        ebsd_labeled_rgb = draw_labeled_ebsd(ipf_512, lbl_512, cands)

        # Map chosen target center from quadrant um -> raw 2122x2122 BSE pixel coordinate
        raw_cx = (ox + x0 + chosen["cx_um"] + 0.5) * r_px_per_um - 0.5
        raw_cy = (oy + y0 + chosen["cy_um"] + 0.5) * r_px_per_um - 0.5
        bse_u8 = render_bse_disc_from_raw(
            lc["b_raw_filt"], raw_cx, raw_cy, r_px_per_um, ang_deg, flip, scale_jitter, rng
        )

        print(
            f"  spec {k+1:2d}: z_ebsd={z_ebsd:3d} -> z_bse={z_bse:3d} win=({x0:3d},{y0:3d}) "
            f"align=({ox},{oy},r={lc['peak_r']:.2f}) pers={len(persisting):2d}/24 "
            f"target={c_star['tag']}(rank={c_star['area_rank']:2d},area={c_star['area']:4d},ov={chosen['ov_area']:4d},rad={chosen['rad_ov']:.1f},nb={chosen['nb_pers']:.2f}) "
            f"rot={ang_deg:5.1f} flip={int(flip)} sc={scale_jitter:.3f}"
        )

        records.append(
            {
                "k": k,
                "z_ebsd": z_ebsd,
                "z_bse": z_bse,
                "window_xy": [x0, y0],
                "target_tag": c_star["tag"],
                "target_area_rank": c_star["area_rank"],
                "target_area_um2": c_star["area"],
                "overlap_area_um2": chosen["ov_area"],
                "overlap_radius_um": round(chosen["rad_ov"], 2),
                "neighborhood_persist_frac": round(chosen["nb_pers"], 3),
                "center_um": [chosen["cx_um"], chosen["cy_um"]],
                "center_px": [chosen["cx_512"], chosen["cy_512"]],
                "raw_center": [raw_cx, raw_cy],
                "r_px_per_um": r_px_per_um,
                "angle_deg": round(ang_deg, 2),
                "flip": flip,
                "scale_jitter": round(scale_jitter, 4),
                "ipf_rgb": ipf_512,
                "labeled_rgb": ebsd_labeled_rgb,
                "bse_u8": bse_u8,
                "b_raw_filt": lc["b_raw_filt"],
                "bse_sha256": lc["bse_sha256"],
                "ebsd_ref_sha256": lc["ebsd_ref_sha256"],
            }
        )

    # Independently shuffle EBSD IDs (ebsd_01..16) and BSE IDs (bse_01..16)
    ebsd_perm = rng.permutation(len(records))
    bse_perm = rng.permutation(len(records))
    ebsd_id_of_k = {int(k_orig): f"ebsd_{i + 1:02d}" for i, k_orig in enumerate(ebsd_perm)}
    bse_id_of_k = {int(k_orig): f"bse_{i + 1:02d}" for i, k_orig in enumerate(bse_perm)}

    assets_dir = TASK_DIR / "environment" / "assets"
    if assets_dir.exists():
        shutil.rmtree(assets_dir)
    assets_dir.mkdir(parents=True, exist_ok=True)

    manifest_ebsd = []
    manifest_bse = []
    gt_grains: Dict[str, Any] = {}

    # Write EBSD maps in ebsd_01..16 order
    for i, k_orig in enumerate(ebsd_perm):
        rec = records[int(k_orig)]
        eid = f"ebsd_{i + 1:02d}"
        save_clean_png(rec["ipf_rgb"], assets_dir / "ebsd_ipfz" / f"{eid}.png")
        save_clean_png(rec["labeled_rgb"], assets_dir / "ebsd_labeled" / f"{eid}.png")
        manifest_ebsd.append(
            {
                "id": eid,
                "ipfz_path": f"ebsd_ipfz/{eid}.png",
                "labeled_path": f"ebsd_labeled/{eid}.png",
                "width": MAP_SZ,
                "height": MAP_SZ,
                "fov_um": QUAD_UM,
                "pixel_size_um": round(QUAD_UM / float(MAP_SZ), 6),
                "candidate_grains": [f"G{g:02d}" for g in range(1, N_CANDIDATES + 1)],
            }
        )

    # Write BSE micrographs in bse_01..16 order
    for i, k_orig in enumerate(bse_perm):
        rec = records[int(k_orig)]
        bid = f"bse_{i + 1:02d}"
        eid = ebsd_id_of_k[int(k_orig)]
        save_clean_png(rec["bse_u8"], assets_dir / "bse" / f"{bid}.png")
        manifest_bse.append(
            {
                "id": bid,
                "path": f"bse/{bid}.png",
                "width": BSE_OUT_SZ,
                "height": BSE_OUT_SZ,
                "nominal_disc_diameter_um": BSE_NOMINAL_DISC_UM,
                "center_px": [BSE_OUT_SZ // 2, BSE_OUT_SZ // 2],
            }
        )
        gt_grains[bid] = {
            "ebsd_id": eid,
            "grain_id": rec["target_tag"],
            "z_ebsd": rec["z_ebsd"],
            "z_bse": rec["z_bse"],
            "window_xy": rec["window_xy"],
            "center_um": rec["center_um"],
            "center_px": rec["center_px"],
            "angle_deg": rec["angle_deg"],
            "flip": rec["flip"],
            "scale_jitter": rec["scale_jitter"],
            "target_area_rank": rec["target_area_rank"],
            "target_area_um2": rec["target_area_um2"],
            "overlap_area_um2": rec["overlap_area_um2"],
            "overlap_radius_um": rec["overlap_radius_um"],
            "neighborhood_persist_frac": rec["neighborhood_persist_frac"],
        }

        if args.qa_sheet is not None:
            # Build aligned QA tile: [Blind BSE | Aligned Raw BSE | Aligned EBSD Labeled]
            raw_cx, raw_cy = rec["raw_center"]
            sc_raw = (2.0 * BSE_DISC_R / BSE_NOMINAL_DISC_UM) / rec["r_px_per_um"]
            Ma_b = cv2.getRotationMatrix2D((raw_cx, raw_cy), 0.0, sc_raw)
            Ma_b[0, 2] += BSE_OUT_SZ / 2.0 - raw_cx
            Ma_b[1, 2] += BSE_OUT_SZ / 2.0 - raw_cy
            al_bse = cv2.warpAffine(rec["b_raw_filt"], Ma_b, (BSE_OUT_SZ, BSE_OUT_SZ), flags=cv2.INTER_CUBIC)
            yy, xx = np.ogrid[:BSE_OUT_SZ, :BSE_OUT_SZ]
            circ = ((yy - (BSE_OUT_SZ - 1) / 2.0) ** 2 + (xx - (BSE_OUT_SZ - 1) / 2.0) ** 2) <= BSE_DISC_R ** 2
            plo, phi = np.percentile(al_bse[circ], [1.5, 98.5])
            au8 = np.clip((al_bse - plo) / max(phi - plo, 1e-6) * 235 + 10, 4, 251).astype(np.uint8)
            au8[~circ] = 0
            abgr = cv2.cvtColor(au8, cv2.COLOR_GRAY2BGR)
            cv2.drawMarker(abgr, (BSE_OUT_SZ // 2, BSE_OUT_SZ // 2), (0, 255, 255), cv2.MARKER_CROSS, 12, 1)

            cx_512, cy_512 = rec["center_px"]
            sc_e = (2.0 * BSE_DISC_R / BSE_NOMINAL_DISC_UM) / scale_e
            Ma_e = cv2.getRotationMatrix2D((cx_512, cy_512), 0.0, sc_e)
            Ma_e[0, 2] += BSE_OUT_SZ / 2.0 - cx_512
            Ma_e[1, 2] += BSE_OUT_SZ / 2.0 - cy_512
            eb_al = cv2.warpAffine(
                cv2.cvtColor(rec["labeled_rgb"], cv2.COLOR_RGB2BGR),
                Ma_e,
                (BSE_OUT_SZ, BSE_OUT_SZ),
                flags=cv2.INTER_LINEAR,
            )
            eb_al[~circ] = 0
            cv2.drawMarker(eb_al, (BSE_OUT_SZ // 2, BSE_OUT_SZ // 2), (0, 255, 255), cv2.MARKER_CROSS, 12, 1)

            blind_bgr = cv2.cvtColor(rec["bse_u8"], cv2.COLOR_GRAY2BGR)
            row = np.hstack([blind_bgr, abgr, eb_al])
            cv2.putText(
                row,
                f"{bid}->{eid}:{rec['target_tag']} (z={rec['z_ebsd']}->{rec['z_bse']}, r={rec['target_area_rank']}, rad={rec['overlap_radius_um']:.1f})",
                (6, 16),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.42,
                (0, 255, 255),
                1,
                cv2.LINE_AA,
            )
            qa_tiles.append(row)

    manifest = {
        "task_id": "ind-ebsd-graintrack-001",
        "delta_z_um": DZ_SLICES * STEP_UM,
        "ebsd_maps": manifest_ebsd,
        "bse_micrographs": manifest_bse,
    }
    (assets_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    gt_obj = {
        "task_id": "ind-ebsd-graintrack-001",
        "delta_z_slices": DZ_SLICES,
        "delta_z_um": DZ_SLICES * STEP_UM,
        "valid_ebsd_ids": [f"ebsd_{i:02d}" for i in range(1, len(SPEC_BLOCKS) + 1)],
        "valid_grain_ids": [f"G{g:02d}" for g in range(1, N_CANDIDATES + 1)],
        "grains": gt_grains,
    }
    gt_path = TASK_DIR / "tests" / "ground_truth.json"
    gt_path.write_text(json.dumps(gt_obj, indent=2) + "\n", encoding="utf-8")

    # Write executable oracle solution/solve.sh
    oracle_payload = {
        "grains": {
            bid: {"ebsd_id": v["ebsd_id"], "grain_id": v["grain_id"]}
            for bid, v in sorted(gt_grains.items())
        }
    }
    solve_sh = TASK_DIR / "solution" / "solve.sh"
    solve_sh.parent.mkdir(parents=True, exist_ok=True)
    solve_sh.write_text(
        "#!/usr/bin/env bash\n"
        "set -euo pipefail\n"
        'workspace="${VLE_WORKSPACE_DIR:-/workspace}"\n'
        'cat <<\'JSON\' > "$workspace/answer.json"\n'
        + json.dumps(oracle_payload, indent=2)
        + "\nJSON\n",
        encoding="utf-8",
    )
    os.chmod(solve_sh, os.stat(solve_sh).st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    test_sh = TASK_DIR / "tests" / "test.sh"
    if test_sh.exists():
        os.chmod(test_sh, os.stat(test_sh).st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

    if args.qa_sheet is not None and qa_tiles:
        # 2 columns x 8 rows of (3*224 = 672) x 224 tiles -> 1344 x 1792
        left_col = np.vstack(qa_tiles[:8])
        right_col = np.vstack(qa_tiles[8:16])
        sheet = np.hstack([left_col, right_col])
        args.qa_sheet.parent.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(args.qa_sheet), sheet, [cv2.IMWRITE_JPEG_QUALITY, 92])
        print(f"Saved 16-specimen QA contact sheet: {args.qa_sheet}")

    # Compute total asset size
    tot_bytes = sum(p.stat().st_size for p in assets_dir.rglob("*") if p.is_file())
    ranks = [v["target_area_rank"] for v in gt_grains.values()]
    print(f"\nDONE! Total assets={tot_bytes / (1024*1024):.2f} MiB, target area ranks={sorted(ranks)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
