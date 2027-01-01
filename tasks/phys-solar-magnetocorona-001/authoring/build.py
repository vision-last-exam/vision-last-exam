#!/usr/bin/env python3
"""
Deterministic asset, ground-truth, oracle, and provenance builder for `phys-solar-magnetocorona-001`.

Source: NASA Solar Dynamics Observatory (SDO) / Stanford JSOC (US Government Public Domain)
  - HMI Line-of-Sight Magnetograms (`hmi.M_720s`)
  - AIA 94 A (Fe XVIII, ~6.3 MK) Hot Extreme-Ultraviolet Coronal Imagery (`aia.lev1_euv_12s[? WAVELNTH=94 ?]`)
  Co-registered onto a shared 0.60 arcsec/px helioprojective grid using exact spacecraft WCS
  pointing headers (`CRPIX1/2`, `CDELT1/2`, `CROTA2`) across 10 independent Solar Cycle 25 epochs.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import pathlib
from typing import Any, Dict, List

import cv2
import numpy as np
from scipy.ndimage import gaussian_filter

TASK_DIR = pathlib.Path(__file__).resolve().parent.parent
DEFAULT_POOL_DIR = pathlib.Path("sdo_cache")

# 16 highest-SNR, strictly asymmetric multipolar ARs in AIA 94 A spanning all 10 Solar Cycle 25 epochs
SELECTED_16_INDICES = [0, 1, 2, 4, 6, 7, 8, 9, 10, 12, 13, 15, 16, 17, 18, 19]

HMI_SZ = 224
ROI_SZ = 124
ARCSEC_PX = 0.60
R_HMI_ARCSEC = 128.0    # 256 arcsec nominal HMI disc diameter (~1.25 arcsec/px, 2.08x downsampled)
R_ROI_ARCSEC = 64.0     # 128 arcsec nominal AIA 94 A sub-ROI diameter (~1.13 arcsec/px, 0.50 diameter ratio)
SCALE_JIT = 0.08
SIG_HMI = 1.75          # Isotropic anti-aliasing blur (eliminates 2.08x resampling aliasing)
SIG_AIA = 1.85
DITH_HMI = 3.5
DITH_AIA = 3.5
POS_TOL_PX = 18.0       # <= 22.5 arcsec
ANG_TOL_DEG = 15.0
BUILD_SEED = 2026123107


def sha256_file(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()


def render_hmi_diverging_bgr(v_norm: np.ndarray, alpha: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """Diverging bipolar magnetogram: blue (-B_z), neutral gray (0), red (+B_z) with subtle scalar dither."""
    vn = np.clip(v_norm + rng.normal(0.0, DITH_HMI / 120.0, v_norm.shape), -1.0, 1.0)
    pos = np.maximum(0.0, vn)
    neg = np.maximum(0.0, -vn)
    bgr = np.empty((vn.shape[0], vn.shape[1], 3), dtype=np.float32)
    bgr[..., 2] = 128.0 + 127.0 * pos - 128.0 * neg   # R
    bgr[..., 1] = 128.0 - 118.0 * (pos + neg)         # G
    bgr[..., 0] = 128.0 + 127.0 * neg - 128.0 * pos   # B
    return np.clip(bgr * alpha[..., None], 0, 255).astype(np.uint8)


def render_aia_inferno_bgr(a_norm_u8: np.ndarray, alpha: np.ndarray) -> np.ndarray:
    """Canonical NASA SDO AIA 94 A log-intensity inferno colormap with clean circular alpha mask."""
    col = cv2.applyColorMap(a_norm_u8, cv2.COLORMAP_INFERNO).astype(np.float32)
    return np.clip(col * alpha[..., None], 0, 255).astype(np.uint8)


def build_task(pool_dir: pathlib.Path, num_samples: int = 16, save_overlay_dir: pathlib.Path | None = None) -> None:
    npz = np.load(pool_dir / "sdo_multipolar20_aia94.npz")
    pool_meta: List[Dict[str, Any]] = json.loads((pool_dir / "sdo_multipolar20.json").read_text(encoding="utf-8"))
    hmi0, aia0 = npz["hmi"].astype(np.float32), npz["aia"].astype(np.float32)
    assert len(pool_meta) == 20, f"Expected 20-AR pool, got {len(pool_meta)}"

    if num_samples == 16:
        selected_indices = list(SELECTED_16_INDICES)
    elif num_samples == 20:
        selected_indices = list(range(20))
    else:
        raise ValueError("num_samples must be 16 or 20")

    src_sz = int(hmi0.shape[1])  # 480 px = 288 arcsec @ 0.60 arcsec/px
    half_arcsec = (src_sz / 2.0) * ARCSEC_PX
    sc_c = (src_sz - 1) / 2.0

    # Verify strict same-date non-overlap and strict interior crop bounds
    worst_hmi_rad = R_HMI_ARCSEC / (1.0 - SCALE_JIT)
    worst_hmi_diam = 2.0 * worst_hmi_rad
    assert worst_hmi_rad < half_arcsec - 3.0, f"Worst-case radius {worst_hmi_rad:.1f}'' exceeds half crop {half_arcsec:.1f}''"

    min_same_date_arcsec = 1e9
    for i in range(len(pool_meta)):
        for j in range(i + 1, len(pool_meta)):
            if pool_meta[i]["date"] == pool_meta[j]["date"]:
                d_arc = math.hypot(pool_meta[i]["cx"] - pool_meta[j]["cx"], pool_meta[i]["cy"] - pool_meta[j]["cy"]) * ARCSEC_PX
                if d_arc < min_same_date_arcsec:
                    min_same_date_arcsec = d_arc
    assert worst_hmi_diam < min_same_date_arcsec - 40.0, (
        f"Same-date overlap guard failed: min_dist={min_same_date_arcsec:.1f}'' vs worst_diam={worst_hmi_diam:.1f}''"
    )

    sel_set = set(selected_indices)
    pool20_manifest = []
    for i, m in enumerate(pool_meta):
        pool20_manifest.append({
            "pool_id": i,
            "date": m["date"],
            "t_hmi": m["t_hmi"],
            "t_aia": m["t_aia"],
            "selected_in_n16": i in sel_set,
            "aia_cx": int(m["cx"]),
            "aia_cy": int(m["cy"]),
            "r_rsun": float(m["r_rsun"]),
            "mean_absB_G": float(m["mean_absB"]),
            "pos_frac": float(m["pos_frac"]),
            "neg_frac": float(m["neg_frac"]),
            "asym": float(m["asym"]),
        })
    (TASK_DIR / "authoring" / "pool20_manifest.json").write_text(
        json.dumps(
            {
                "dataset": "NASA SDO HMI (hmi.M_720s) + AIA 94 A (aia.lev1_euv_12s)",
                "license": "Public Domain (US Government Work / NASA SDO Open Data)",
                "min_same_date_center_spacing_arcsec": round(min_same_date_arcsec, 1),
                "nominal_hmi_diameter_arcsec": round(2.0 * R_HMI_ARCSEC, 1),
                "worst_case_hmi_diameter_arcsec": round(worst_hmi_diam, 1),
                "sites": pool20_manifest,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    rng = np.random.default_rng(BUILD_SEED)
    N = len(selected_indices)

    yy_h, xx_h = np.mgrid[:HMI_SZ, :HMI_SZ]
    ch = (HMI_SZ - 1) / 2.0
    Rh_out = HMI_SZ * 0.458
    rr_h = np.hypot(yy_h - ch, xx_h - ch)
    alpha_h = np.clip((Rh_out - rr_h) / 1.5 + 0.5, 0.0, 1.0).astype(np.float32)

    yy_r, xx_r = np.mgrid[:ROI_SZ, :ROI_SZ]
    cr = (ROI_SZ - 1) / 2.0
    Rr_out = ROI_SZ * 0.458
    rr_r = np.hypot(yy_r - cr, xx_r - cr)
    alpha_r = np.clip((Rr_out - rr_r) / 1.5 + 0.5, 0.0, 1.0).astype(np.float32)
    mask_r = rr_r <= (Rr_out - 3.0)

    hmi_half_src = (R_HMI_ARCSEC / half_arcsec) * (src_sz / 2.0)
    roi_half_src = (R_ROI_ARCSEC / half_arcsec) * (src_sz / 2.0)
    yy0, xx0 = np.ogrid[:src_sz, :src_sz]

    def sample_hmi(img: np.ndarray, base_ang: float, sc_h: float) -> np.ndarray:
        tb = math.radians(base_ang)
        cb, sb = math.cos(tb), math.sin(tb)
        ox = (xx_h - ch) / Rh_out * hmi_half_src / sc_h
        oy = (yy_h - ch) / Rh_out * hmi_half_src / sc_h
        sx = (sc_c + ox * cb - oy * sb).astype(np.float32)
        sy = (sc_c + ox * sb + oy * cb).astype(np.float32)
        return cv2.remap(img.astype(np.float32), sx, sy, interpolation=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT_101)

    def sample_roi_flip_first(
        img: np.ndarray, base_ang: float, align_ang: float, sc_r: float, flip: bool, cx_src: float, cy_src: float
    ) -> np.ndarray:
        u0 = -(xx_r - cr) if flip else (xx_r - cr)
        v0 = yy_r - cr
        ta = math.radians(align_ang)
        ca, sa = math.cos(ta), math.sin(ta)
        d_hx = (u0 * ca - v0 * sa) / Rr_out * roi_half_src / sc_r
        d_hy = (u0 * sa + v0 * ca) / Rr_out * roi_half_src / sc_r
        tb = math.radians(base_ang)
        cb, sb = math.cos(tb), math.sin(tb)
        sx = (cx_src + d_hx * cb - d_hy * sb).astype(np.float32)
        sy = (cy_src + d_hx * sb + d_hy * cb).astype(np.float32)
        return cv2.remap(img.astype(np.float32), sx, sy, interpolation=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT_101)

    hmi_order = rng.permutation(N)
    aia_order = rng.permutation(N)
    flip_flags = rng.permutation([True] * (N // 2) + [False] * (N - N // 2))

    records = []
    for k, pool_idx in enumerate(selected_indices):
        # Smooth physical tanh(B_z / 380 G) and log1p(AIA) prior to 2.08x downsampling
        hf = gaussian_filter(np.tanh(hmi0[pool_idx] / 380.0), sigma=SIG_HMI)
        af = gaussian_filter(np.log1p(np.maximum(0.0, aia0[pool_idx])), sigma=SIG_AIA)

        # Normalized scoring maps solely for selecting rich asymmetric off-center sub-ROIs
        a_lo0, a_hi0 = np.percentile(af, [5.0, 99.5])
        a_sc = np.clip((af - a_lo0) / max(1e-5, a_hi0 - a_lo0), 0.0, 1.0)
        gx_a = cv2.Sobel(a_sc.astype(np.float32), cv2.CV_32F, 1, 0, ksize=3)
        gy_a = cv2.Sobel(a_sc.astype(np.float32), cv2.CV_32F, 0, 1, ksize=3)
        g_a = np.hypot(gx_a, gy_a)

        base_ang = float(rng.uniform(0.0, 360.0))
        align_ang = round(float(rng.uniform(0.0, 360.0)), 2)
        if align_ang >= 360.0:
            align_ang = 0.0
        sc_h = float(rng.uniform(1.0 - SCALE_JIT, 1.0 + SCALE_JIT))
        sc_r = float(rng.uniform(1.0 - SCALE_JIT, 1.0 + SCALE_JIT))
        fl = bool(flip_flags[k])

        max_shift_arc = (R_HMI_ARCSEC / sc_h) - (R_ROI_ARCSEC / sc_r) - 6.0
        max_shift_px = max(24.0, (max_shift_arc / half_arcsec) * (src_sz / 2.0))
        inner_r_px = (roi_half_src / sc_r) * 0.82

        # Pick an off-center sub-ROI capturing crisp 6.3 MK hot coronal loops + both magnetic polarities
        best_pos = None
        for _ in range(128):
            rad = float(rng.uniform(max_shift_px * 0.35, max_shift_px * 0.88))
            phi = float(rng.uniform(0.0, 2.0 * math.pi))
            dx_s, dy_s = rad * math.cos(phi), rad * math.sin(phi)
            dm_in = (yy0 - (sc_c + dy_s)) ** 2 + (xx0 - (sc_c + dx_s)) ** 2 <= inner_r_px ** 2
            h_v = hf[dm_in]
            a_v = a_sc[dm_in]
            ga_v = g_a[dm_in]
            pos_f = float(np.mean(h_v > 0.30))
            neg_f = float(np.mean(h_v < -0.30))
            bi_gate = 1.0 if (pos_f >= 0.025 and neg_f >= 0.025) else 0.30
            loop_score = float(np.std(a_v)) + 2.0 * float(np.mean(ga_v)) + 0.8 * float(np.mean(a_v > 0.38))
            sc_cand = bi_gate * loop_score
            if best_pos is None or sc_cand > best_pos[0]:
                best_pos = (sc_cand, dx_s, dy_s)
        _, dx_s, dy_s = best_pos

        hmi_r = sample_hmi(hf, base_ang, sc_h)
        aia_r = sample_roi_flip_first(af, base_ang, align_ang, sc_r, fl, sc_c + dx_s, sc_c + dy_s)

        tb = math.radians(base_ang)
        cb, sb_ = math.cos(tb), math.sin(tb)
        cx_hmi = (dx_s * cb + dy_s * sb_) * sc_h / hmi_half_src * Rh_out + ch
        cy_hmi = (-dx_s * sb_ + dy_s * cb) * sc_h / hmi_half_src * Rh_out + ch
        scale_px = (R_ROI_ARCSEC / R_HMI_ARCSEC) * (sc_h / sc_r) * (Rh_out / Rr_out)

        hmi_bgr_u8 = render_hmi_diverging_bgr(hmi_r, alpha_h, rng)
        alo, ahi = np.percentile(aia_r[mask_r], [2.0, 99.6])
        aia_u8_s = np.clip((aia_r - alo) / max(1e-5, ahi - alo) * 250.0 + rng.normal(0.0, DITH_AIA, aia_r.shape), 0, 255).astype(np.uint8)
        aia_bgr_u8 = render_aia_inferno_bgr(aia_u8_s, alpha_r)

        records.append({
            "internal_k": k,
            "pool_id": pool_idx,
            "date": pool_meta[pool_idx]["date"],
            "t_hmi": pool_meta[pool_idx]["t_hmi"],
            "t_aia": pool_meta[pool_idx]["t_aia"],
            "aia_cx": int(pool_meta[pool_idx]["cx"]),
            "aia_cy": int(pool_meta[pool_idx]["cy"]),
            "r_rsun": float(pool_meta[pool_idx]["r_rsun"]),
            "hmi_bgr_u8": hmi_bgr_u8,
            "aia_bgr_u8": aia_bgr_u8,
            "cx_hmi": round(float(cx_hmi), 2),
            "cy_hmi": round(float(cy_hmi), 2),
            "flip": fl,
            "angle_deg": align_ang,
            "scale_px": round(float(scale_px), 5),
            "sc_h": round(float(sc_h), 5),
            "sc_r": round(float(sc_r), 5),
            "base_ang": round(float(base_ang), 3),
            "aia_abs_ang": round(float((base_ang - align_ang) % 360.0), 3),
        })

    hmi_dir = TASK_DIR / "environment" / "assets" / "hmi"
    aia_dir = TASK_DIR / "environment" / "assets" / "aia"
    hmi_dir.mkdir(parents=True, exist_ok=True)
    aia_dir.mkdir(parents=True, exist_ok=True)
    for p in list(hmi_dir.glob("*.png")) + list(aia_dir.glob("*.png")):
        p.unlink()

    k_to_hmi_id: Dict[int, str] = {}
    hmi_manifest = []
    hmi_hashes = {}
    for pos, k in enumerate(hmi_order):
        hid = f"hmi_{pos + 1:02d}"
        k_to_hmi_id[int(k)] = hid
        out_p = hmi_dir / f"{hid}.png"
        cv2.imwrite(str(out_p), records[int(k)]["hmi_bgr_u8"], [cv2.IMWRITE_PNG_COMPRESSION, 9])
        hmi_manifest.append({"id": hid, "path": f"/workspace/hmi/{hid}.png", "width": HMI_SZ, "height": HMI_SZ})
        hmi_hashes[hid] = sha256_file(out_p)

    aia_manifest = []
    aia_hashes = {}
    gt_alignments: Dict[str, Dict[str, Any]] = {}
    oracle_alignments: Dict[str, Dict[str, Any]] = {}
    prov_items = []

    for pos, k in enumerate(aia_order):
        aid = f"aia_{pos + 1:02d}"
        rec = records[int(k)]
        hid = k_to_hmi_id[int(k)]
        out_p = aia_dir / f"{aid}.png"
        cv2.imwrite(str(out_p), rec["aia_bgr_u8"], [cv2.IMWRITE_PNG_COMPRESSION, 9])
        aia_manifest.append({"id": aid, "path": f"/workspace/aia/{aid}.png", "width": ROI_SZ, "height": ROI_SZ})
        aia_hashes[aid] = sha256_file(out_p)

        gt_alignments[aid] = {
            "hmi_id": hid,
            "center": [rec["cx_hmi"], rec["cy_hmi"]],
            "flip": rec["flip"],
            "angle_deg": rec["angle_deg"],
            "scale_px": rec["scale_px"],
            "base_ang_deg": rec["base_ang"],
            "aia_abs_ang_deg": rec["aia_abs_ang"],
            "pool_id": rec["pool_id"],
            "date": rec["date"],
        }
        oracle_alignments[aid] = {
            "hmi_id": hid,
            "center": [rec["cx_hmi"], rec["cy_hmi"]],
            "flip": rec["flip"],
            "angle_deg": rec["angle_deg"],
        }
        prov_items.append({
            "aia_id": aid,
            "hmi_id": hid,
            "pool_id": rec["pool_id"],
            "date": rec["date"],
            "t_hmi": rec["t_hmi"],
            "t_aia": rec["t_aia"],
            "aia_cx": rec["aia_cx"],
            "aia_cy": rec["aia_cy"],
            "r_rsun": rec["r_rsun"],
            "hmi_sha256": hmi_hashes[hid],
            "aia_sha256": aia_hashes[aid],
            "sc_h": rec["sc_h"],
            "sc_r": rec["sc_r"],
            "scale_px": rec["scale_px"],
        })

    manifest = {
        "task_id": "phys-solar-magnetocorona-001",
        "num_pairs": N,
        "hmi_nominal_diameter_arcsec": round(2.0 * R_HMI_ARCSEC, 1),
        "aia_nominal_diameter_arcsec": round(2.0 * R_ROI_ARCSEC, 1),
        "hmi_images": hmi_manifest,
        "aia_images": aia_manifest,
    }
    (TASK_DIR / "environment" / "assets" / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )

    gt_doc = {
        "task_id": "phys-solar-magnetocorona-001",
        "hmi_size_px": HMI_SZ,
        "aia_size_px": ROI_SZ,
        "pos_tolerance_px": POS_TOL_PX,
        "angle_tolerance_deg": ANG_TOL_DEG,
        "valid_hmi_ids": [f"hmi_{i + 1:02d}" for i in range(N)],
        "alignments": gt_alignments,
    }
    (TASK_DIR / "tests" / "ground_truth.json").write_text(json.dumps(gt_doc, indent=2) + "\n", encoding="utf-8")

    oracle_json = json.dumps({"alignments": oracle_alignments}, indent=2)
    solve_sh = (
        "#!/usr/bin/env bash\n"
        "set -euo pipefail\n"
        'workspace="${VLE_WORKSPACE_DIR:-/workspace}"\n'
        'cat <<\'JSON\' > "$workspace/answer.json"\n'
        f"{oracle_json}\n"
        "JSON\n"
    )
    solve_path = TASK_DIR / "solution" / "solve.sh"
    solve_path.write_text(solve_sh, encoding="utf-8")
    solve_path.chmod(0o755)
    (TASK_DIR / "tests" / "test.sh").chmod(0o755)
    (TASK_DIR / "tests" / "evaluate.py").chmod(0o755)

    prov_doc = {
        "task_id": "phys-solar-magnetocorona-001",
        "source_dataset": "NASA SDO HMI (hmi.M_720s) + AIA 94 A (aia.lev1_euv_12s) via Stanford JSOC",
        "license": "Public Domain (US Government Work / NASA SDO Open Data)",
        "build_params": {
            "num_samples": N,
            "seed": BUILD_SEED,
            "hmi_sz": HMI_SZ,
            "roi_sz": ROI_SZ,
            "r_hmi_arcsec": R_HMI_ARCSEC,
            "r_roi_arcsec": R_ROI_ARCSEC,
            "scale_jit": SCALE_JIT,
            "sig_hmi": SIG_HMI,
            "sig_aia": SIG_AIA,
            "dith_hmi": DITH_HMI,
            "dith_aia": DITH_AIA,
            "hmi_tanh_scale_G": 380.0,
            "transform_convention": "flip_first_then_cw_rotate",
            "pos_tol_px": POS_TOL_PX,
            "angle_tol_deg": ANG_TOL_DEG,
            "min_same_date_spacing_arcsec": round(min_same_date_arcsec, 1),
        },
        "items": prov_items,
    }
    (TASK_DIR / "authoring" / "provenance.json").write_text(json.dumps(prov_doc, indent=2) + "\n", encoding="utf-8")

    if save_overlay_dir is not None:
        save_overlay_dir.mkdir(parents=True, exist_ok=True)
        rows = []
        for aid in [f"aia_{i + 1:02d}" for i in range(N)]:
            g = gt_alignments[aid]
            hid = g["hmi_id"]
            hb = cv2.imread(str(hmi_dir / f"{hid}.png"), cv2.IMREAD_COLOR)
            ab = cv2.imread(str(aia_dir / f"{aid}.png"), cv2.IMREAD_COLOR)

            # EXACT FORWARD TRANSFORM FROM instruction.md:
            step1 = cv2.flip(ab, 1) if g["flip"] else ab.copy()
            Mat = cv2.getRotationMatrix2D((cr, cr), -g["angle_deg"], 1.0)
            step2 = cv2.warpAffine(step1, Mat, (ROI_SZ, ROI_SZ), flags=cv2.INTER_LINEAR)
            new_sz = max(16, int(round(ROI_SZ * g["scale_px"])))
            step3 = cv2.resize(step2, (new_sz, new_sz), interpolation=cv2.INTER_AREA)
            target_R = Rr_out * g["scale_px"]
            ov = hb.copy()
            cx, cy = g["center"]
            x0 = int(round(cx - new_sz / 2.0))
            y0 = int(round(cy - new_sz / 2.0))
            yyv, xxv = np.mgrid[:new_sz, :new_sz]
            mv = np.hypot(yyv - (new_sz - 1) / 2.0, xxv - (new_sz - 1) / 2.0) <= target_R
            for dy_i in range(new_sz):
                ey = y0 + dy_i
                if not (0 <= ey < HMI_SZ):
                    continue
                for dx_i in range(new_sz):
                    ex = x0 + dx_i
                    if 0 <= ex < HMI_SZ and mv[dy_i, dx_i]:
                        ov[ey, ex] = np.clip(0.45 * ov[ey, ex] + 0.72 * step3[dy_i, dx_i], 0, 255).astype(np.uint8)
            cv2.circle(ov, (int(round(cx)), int(round(cy))), int(round(target_R)), (0, 255, 255), 1, cv2.LINE_AA)

            a_pad = np.zeros_like(hb)
            off = (HMI_SZ - ROI_SZ) // 2
            a_pad[off:off + ROI_SZ, off:off + ROI_SZ] = ab
            cv2.putText(hb, f"{hid} ({g['date']})", (4, 15), cv2.FONT_HERSHEY_SIMPLEX, 0.36, (0, 255, 255), 1)
            cv2.putText(a_pad, f"{aid} fl={int(g['flip'])} th={g['angle_deg']:.0f}", (4, 15), cv2.FONT_HERSHEY_SIMPLEX, 0.36, (0, 255, 255), 1)
            cv2.putText(ov, f"GT c=({cx:.0f},{cy:.0f})", (4, 15), cv2.FONT_HERSHEY_SIMPLEX, 0.36, (0, 255, 255), 1)
            rows.append(np.hstack([hb, a_pad, ov]))

        grid = []
        for i in range(0, len(rows), 2):
            a = rows[i]
            b = rows[i + 1] if i + 1 < len(rows) else np.zeros_like(a)
            grid.append(np.hstack([a, np.full((a.shape[0], 6, 3), 65, np.uint8), b]))
        sheet_p = save_overlay_dir / f"sdo_final{N}_verify.jpg"
        cv2.imwrite(str(sheet_p), np.vstack(grid), [cv2.IMWRITE_JPEG_QUALITY, 94])
        print(f"Saved exact-convention visual verification collage: {sheet_p}")

    total_kb = sum(p.stat().st_size for p in (TASK_DIR / "environment" / "assets").rglob("*") if p.is_file()) / 1024.0
    print(f"Built phys-solar-magnetocorona-001 (N={N}) cleanly! Total assets size = {total_kb:.1f} KiB")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--pool-dir", type=pathlib.Path, default=DEFAULT_POOL_DIR)
    ap.add_argument("--num-samples", type=int, default=16, choices=[16, 20])
    ap.add_argument("--save-overlay-dir", type=pathlib.Path, default=None)
    args = ap.parse_args()
    build_task(args.pool_dir, num_samples=args.num_samples, save_overlay_dir=args.save_overlay_dir)
