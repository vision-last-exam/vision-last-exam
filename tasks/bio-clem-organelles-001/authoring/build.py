#!/usr/bin/env python3
"""
Asset, ground-truth, oracle, and provenance builder for `bio-clem-organelles-001`.

Source: HHMI Janelia OpenOrganelle `jrc_cos7-11` (CC-BY-4.0, DOI: 10.25378/janelia.13123385)
  - 16 nm FIB-SEM (`recon-1/em/fibsem-uint8/s1`)
  - 26 nm Cryo-PALM single-molecule nanoscopy (`recon-1/lm/mito_palm`, `recon-1/lm/er_palm`)

Default build selects the 16 clearest pure-cytoplasm sites from the 20-site strictly disjoint
pool (min 2D center-to-center spacing = 5.120 um). Pass `--num-samples 20` to build the full
20-sample variant without changing any pipeline logic.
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
DEFAULT_POOL_DIR = pathlib.Path("clem_cache")

# Top 16 densest, crispest pure-cytoplasm sites from the 20-site pool (indices into cos7_clean20)
SELECTED_16_INDICES = [0, 2, 3, 4, 5, 6, 7, 8, 9, 11, 12, 13, 14, 15, 16, 17]

EM_SZ = 224
ROI_SZ = 124
R_EM_NM = 2050.0
R_ROI_NM = 1150.0
HALF_NM = 2400.0
SCALE_JIT = 0.08
SIG_EM = (1.25, 1.72)      # Measured Z/X FIB-SEM MTF equalization (100-img cyclo_err90 = 22.52 deg)
SIG_PALM = (1.90, 2.02)    # Measured Z/X Cryo-PALM equalization + 26nm grid suppression
DITH_EM = 4.5
DITH_PALM = 4.5
POS_TOL_PX = 18.0          # <= 0.36 um
ANG_TOL_DEG = 15.0


def sha256_file(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()


def build_task(
    pool_dir: pathlib.Path,
    num_samples: int = 16,
    save_overlay_dir: pathlib.Path | None = None,
    seed: int | None = None,
) -> None:
    npz = np.load(pool_dir / "cos7_clean20.npz")
    pool_meta: List[Dict[str, Any]] = json.loads((pool_dir / "cos7_clean20.json").read_text(encoding="utf-8"))
    em0, mi_p0, er_p0 = npz["em"], npz["mi_palm"], npz["er_palm"]
    assert len(pool_meta) == 20, f"Expected 20-site pool, got {len(pool_meta)}"

    if num_samples == 16:
        selected_indices = list(SELECTED_16_INDICES)
    elif num_samples == 20:
        selected_indices = list(range(20))
    else:
        raise ValueError("num_samples must be 16 or 20")

    # Verify strict 2D-(Z,X) non-overlap across the full 20-site pool AND selected subset
    pts20 = np.array([[m["z_nm"], m["x_nm"]] for m in pool_meta], dtype=np.float64)
    d20 = np.linalg.norm(pts20[:, None] - pts20[None, :], axis=-1)
    np.fill_diagonal(d20, 1e9)
    min_dist_pool_nm = float(d20.min())
    worst_em_diam_nm = 2.0 * (R_EM_NM / (1.0 - SCALE_JIT))
    assert min_dist_pool_nm >= 5100.0 and worst_em_diam_nm < min_dist_pool_nm, (
        f"Spatial overlap guard failed: min_dist={min_dist_pool_nm:.1f} nm vs worst_diam={worst_em_diam_nm:.1f} nm"
    )

    # Save full 20-site pool manifest inside authoring/ for transparency & 1-command N=20 switch
    sel_set = set(selected_indices)
    pool20_manifest = []
    for i, m in enumerate(pool_meta):
        entry = {
            "pool_id": i,
            "src_tag": m["src_tag"],
            "selected_in_n16": i in sel_set,
            "z_nm": float(m["z_nm"]),
            "y_nm": float(m["y_nm"]),
            "x_nm": float(m["x_nm"]),
            "nearest_neighbor_2d_um": round(float(d20[i].min()) / 1000.0, 3),
        }
        pool20_manifest.append(entry)
    (TASK_DIR / "authoring" / "pool20_manifest.json").write_text(
        json.dumps(
            {
                "dataset": "jrc_cos7-11",
                "doi": "10.25378/janelia.13123385",
                "license": "CC-BY-4.0",
                "min_2d_center_spacing_um": round(min_dist_pool_nm / 1000.0, 3),
                "nominal_em_diameter_um": round(2.0 * R_EM_NM / 1000.0, 3),
                "worst_case_em_diameter_um": round(worst_em_diam_nm / 1000.0, 3),
                "sites": pool20_manifest,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    rng = np.random.default_rng(seed)
    # Draw pixel dither noise from a strictly separate, unseeded OS-entropy generator so
    # PNG residuals share zero PRNG state with pair shuffling, flips, or alignment angles.
    dither_rng = np.random.default_rng()
    N = len(selected_indices)
    src_sz = int(em0.shape[1])  # 300 px = 4800 nm @ 16 nm/px
    sc_c = (src_sz - 1) / 2.0

    yy_e, xx_e = np.mgrid[:EM_SZ, :EM_SZ]
    ce = (EM_SZ - 1) / 2.0
    Re_out = EM_SZ * 0.458
    rr_e = np.hypot(yy_e - ce, xx_e - ce)
    alpha_e = np.clip((Re_out - rr_e) / 1.5 + 0.5, 0.0, 1.0).astype(np.float32)
    mask_e = rr_e <= (Re_out - 3.0)

    yy_r, xx_r = np.mgrid[:ROI_SZ, :ROI_SZ]
    cr = (ROI_SZ - 1) / 2.0
    Rr_out = ROI_SZ * 0.458
    rr_r = np.hypot(yy_r - cr, xx_r - cr)
    alpha_r = np.clip((Rr_out - rr_r) / 1.5 + 0.5, 0.0, 1.0).astype(np.float32)
    mask_r = rr_r <= (Rr_out - 3.0)

    em_half_src = (R_EM_NM / HALF_NM) * (src_sz / 2.0)
    roi_half_src = (R_ROI_NM / HALF_NM) * (src_sz / 2.0)
    yy0, xx0 = np.ogrid[:src_sz, :src_sz]

    def sample_em(img: np.ndarray, base_ang: float, sc_e: float) -> np.ndarray:
        tb = math.radians(base_ang)
        cb, sb = math.cos(tb), math.sin(tb)
        ox = (xx_e - ce) / Re_out * em_half_src / sc_e
        oy = (yy_e - ce) / Re_out * em_half_src / sc_e
        sx = (sc_c + ox * cb - oy * sb).astype(np.float32)
        sy = (sc_c + ox * sb + oy * cb).astype(np.float32)
        return cv2.remap(img.astype(np.float32), sx, sy, interpolation=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT_101)

    def sample_roi_flip_first(
        img: np.ndarray, base_ang: float, align_ang: float, sc_r: float, flip: bool, cx_src: float, cy_src: float
    ) -> np.ndarray:
        """
        Exact forward convention (Flip First, Then Rotate Clockwise by `align_ang`):
          u0 = -(x_p - cr) if flip else +(x_p - cr),  v0 = (y_p - cr)
          x1 = u0 * cos(align_ang) - v0 * sin(align_ang)
          y1 = u0 * sin(align_ang) + v0 * cos(align_ang)
          d_em_x = x1 / Rr_out * roi_half_src / sc_r
          d_em_y = y1 / Rr_out * roi_half_src / sc_r
          sx = cx_src + d_em_x * cos(base_ang) - d_em_y * sin(base_ang)
          sy = cy_src + d_em_x * sin(base_ang) + d_em_y * cos(base_ang)
        """
        u0 = -(xx_r - cr) if flip else (xx_r - cr)
        v0 = yy_r - cr
        ta = math.radians(align_ang)
        ca, sa = math.cos(ta), math.sin(ta)
        d_em_x = (u0 * ca - v0 * sa) / Rr_out * roi_half_src / sc_r
        d_em_y = (u0 * sa + v0 * ca) / Rr_out * roi_half_src / sc_r
        tb = math.radians(base_ang)
        cb, sb = math.cos(tb), math.sin(tb)
        sx = (cx_src + d_em_x * cb - d_em_y * sb).astype(np.float32)
        sy = (cy_src + d_em_x * sb + d_em_y * cb).astype(np.float32)
        return cv2.remap(img.astype(np.float32), sx, sy, interpolation=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT_101)

    # Independent permutations for EM discs and Cryo-PALM ROIs so neither order leaks anything!
    em_order = rng.permutation(N)
    palm_order = rng.permutation(N)
    # Balance chirality flips (exactly N//2 True and N//2 False, randomly shuffled)
    flip_flags = rng.permutation([True] * (N // 2) + [False] * (N - N // 2))

    # Build raw paired records indexed by internal site index k in 0..N-1
    records = []
    for k, pool_idx in enumerate(selected_indices):
        ef = gaussian_filter(em0[pool_idx].astype(np.float32), sigma=SIG_EM)
        erf = gaussian_filter(np.sqrt(np.maximum(0.0, er_p0[pool_idx].astype(np.float32))), sigma=SIG_PALM)
        mif = gaussian_filter(np.sqrt(np.maximum(0.0, mi_p0[pool_idx].astype(np.float32))), sigma=SIG_PALM)

        base_ang = float(rng.uniform(0.0, 360.0))
        align_ang = round(float(rng.uniform(0.0, 360.0)), 2)
        if align_ang >= 360.0:
            align_ang = 0.0
        sc_e = float(rng.uniform(1.0 - SCALE_JIT, 1.0 + SCALE_JIT))
        sc_r = float(rng.uniform(1.0 - SCALE_JIT, 1.0 + SCALE_JIT))
        fl = bool(flip_flags[k])

        max_shift_nm = (R_EM_NM / sc_e) - (R_ROI_NM / sc_r) - 70.0
        max_shift_px = max(20.0, (max_shift_nm / HALF_NM) * (src_sz / 2.0))
        inner_r_px = (roi_half_src / sc_r) * 0.78

        best_pos = None
        for _ in range(64):
            rad = float(rng.uniform(max_shift_px * 0.42, max_shift_px * 0.94))
            phi = float(rng.uniform(0.0, 2.0 * math.pi))
            dx_s, dy_s = rad * math.cos(phi), rad * math.sin(phi)
            dm_in = (yy0 - (sc_c + dy_s)) ** 2 + (xx0 - (sc_c + dx_s)) ** 2 <= inner_r_px ** 2
            vals = mif[dm_in]
            m_val = float(vals.mean()) + 0.65 * (float(np.percentile(vals, 90)) - float(np.percentile(vals, 40)))
            if best_pos is None or m_val > best_pos[0]:
                best_pos = (m_val, dx_s, dy_s)
        _, dx_s, dy_s = best_pos

        em_r = sample_em(ef, base_ang, sc_e)
        er_r = sample_roi_flip_first(erf, base_ang, align_ang, sc_r, fl, sc_c + dx_s, sc_c + dy_s)
        mi_r = sample_roi_flip_first(mif, base_ang, align_ang, sc_r, fl, sc_c + dx_s, sc_c + dy_s)
        em_sub = sample_roi_flip_first(ef, base_ang, align_ang, sc_r, fl, sc_c + dx_s, sc_c + dy_s)

        tb = math.radians(base_ang)
        cb, sb_ = math.cos(tb), math.sin(tb)
        cx_em = (dx_s * cb + dy_s * sb_) * sc_e / em_half_src * Re_out + ce
        cy_em = (-dx_s * sb_ + dy_s * cb) * sc_e / em_half_src * Re_out + ce
        scale_px = (R_ROI_NM / R_EM_NM) * (sc_e / sc_r) * (Re_out / Rr_out)

        lo, hi = np.percentile(em_r[mask_e], [1.0, 99.0])
        em_n = np.clip(
            (em_r - lo) / max(1e-5, hi - lo) * 236.0 + 10.0 + dither_rng.normal(0.0, DITH_EM, em_r.shape),
            0,
            255,
        )
        em_u8 = np.clip(em_n * alpha_e, 0, 255).astype(np.uint8)

        em_sub_n = np.clip(
            (em_sub - lo) / max(1e-5, hi - lo) * 236.0 + 10.0 + dither_rng.normal(0.0, DITH_EM, em_sub.shape),
            0,
            255,
        )
        em_sub_u8 = np.clip(em_sub_n * alpha_r, 0, 255).astype(np.uint8)

        elo, ehi = np.percentile(er_r[mask_r], [52.0, 99.7])
        mlo, mhi = np.percentile(mi_r[mask_r], [52.0, 99.7])
        er_n = np.clip(
            (er_r - elo) / max(1e-5, ehi - elo) * 252.0 + dither_rng.normal(0.0, DITH_PALM, er_r.shape),
            0,
            255,
        )
        mi_n = np.clip(
            (mi_r - mlo) / max(1e-5, mhi - mlo) * 252.0 + dither_rng.normal(0.0, DITH_PALM, mi_r.shape),
            0,
            255,
        )
        bgr = np.zeros((ROI_SZ, ROI_SZ, 3), dtype=np.float32)
        bgr[..., 1] = er_n
        bgr[..., 0] = mi_n
        bgr[..., 2] = mi_n
        palm_u8 = np.clip(bgr * alpha_r[..., None], 0, 255).astype(np.uint8)

        records.append({
            "internal_k": k,
            "pool_id": pool_idx,
            "src_tag": pool_meta[pool_idx]["src_tag"],
            "z_nm": float(pool_meta[pool_idx]["z_nm"]),
            "y_nm": float(pool_meta[pool_idx]["y_nm"]),
            "x_nm": float(pool_meta[pool_idx]["x_nm"]),
            "em_u8": em_u8,
            "palm_u8": palm_u8,
            "em_sub_u8": em_sub_u8,
            "cx_em": round(float(cx_em), 2),
            "cy_em": round(float(cy_em), 2),
            "flip": fl,
            "angle_deg": align_ang,
            "scale_px": round(float(scale_px), 5),
            "sc_e": round(float(sc_e), 5),
            "sc_r": round(float(sc_r), 5),
            "base_ang": round(float(base_ang), 3),
            "palm_abs_ang": round(float((base_ang - align_ang) % 360.0), 3),
        })

    # Clean output asset directories
    em_dir = TASK_DIR / "environment" / "assets" / "em"
    palm_dir = TASK_DIR / "environment" / "assets" / "palm"
    em_dir.mkdir(parents=True, exist_ok=True)
    palm_dir.mkdir(parents=True, exist_ok=True)
    for p in list(em_dir.glob("*.png")) + list(palm_dir.glob("*.png")):
        p.unlink()

    # Assign shuffled public EM IDs (em_01..em_N) and PALM IDs (palm_01..palm_N)
    k_to_em_id: Dict[int, str] = {}
    em_manifest = []
    em_hashes = {}
    for pos, k in enumerate(em_order):
        eid = f"em_{pos + 1:02d}"
        k_to_em_id[int(k)] = eid
        out_p = em_dir / f"{eid}.png"
        cv2.imwrite(str(out_p), records[int(k)]["em_u8"], [cv2.IMWRITE_PNG_COMPRESSION, 9])
        em_manifest.append({"id": eid, "path": f"/workspace/em/{eid}.png", "width": EM_SZ, "height": EM_SZ})
        em_hashes[eid] = sha256_file(out_p)

    palm_manifest = []
    palm_hashes = {}
    gt_alignments: Dict[str, Dict[str, Any]] = {}
    oracle_alignments: Dict[str, Dict[str, Any]] = {}
    prov_items = []
    em_sub_by_palm: Dict[str, np.ndarray] = {}

    for pos, k in enumerate(palm_order):
        pid = f"palm_{pos + 1:02d}"
        rec = records[int(k)]
        eid = k_to_em_id[int(k)]
        out_p = palm_dir / f"{pid}.png"
        cv2.imwrite(str(out_p), rec["palm_u8"], [cv2.IMWRITE_PNG_COMPRESSION, 9])
        palm_manifest.append({"id": pid, "path": f"/workspace/palm/{pid}.png", "width": ROI_SZ, "height": ROI_SZ})
        palm_hashes[pid] = sha256_file(out_p)
        em_sub_by_palm[pid] = rec["em_sub_u8"]

        gt_alignments[pid] = {
            "em_id": eid,
            "center": [rec["cx_em"], rec["cy_em"]],
            "flip": rec["flip"],
            "angle_deg": rec["angle_deg"],
            "scale_px": rec["scale_px"],
            "base_ang_deg": rec["base_ang"],
            "palm_abs_ang_deg": rec["palm_abs_ang"],
            "pool_id": rec["pool_id"],
            "src_tag": rec["src_tag"],
        }
        oracle_alignments[pid] = {
            "em_id": eid,
            "center": [rec["cx_em"], rec["cy_em"]],
            "flip": rec["flip"],
            "angle_deg": rec["angle_deg"],
        }
        prov_items.append({
            "palm_id": pid,
            "em_id": eid,
            "pool_id": rec["pool_id"],
            "src_tag": rec["src_tag"],
            "z_nm": rec["z_nm"],
            "y_nm": rec["y_nm"],
            "x_nm": rec["x_nm"],
            "em_sha256": em_hashes[eid],
            "palm_sha256": palm_hashes[pid],
            "sc_e": rec["sc_e"],
            "sc_r": rec["sc_r"],
            "scale_px": rec["scale_px"],
        })

    # Write public workspace manifest.json (ZERO ground-truth metadata!)
    manifest = {
        "task_id": "bio-clem-organelles-001",
        "num_pairs": N,
        "em_nominal_diameter_um": round(2.0 * R_EM_NM / 1000.0, 2),
        "palm_nominal_diameter_um": round(2.0 * R_ROI_NM / 1000.0, 2),
        "em_images": em_manifest,
        "palm_images": palm_manifest,
    }
    (TASK_DIR / "environment" / "assets" / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )

    # Write tests/ground_truth.json
    gt_doc = {
        "task_id": "bio-clem-organelles-001",
        "em_size_px": EM_SZ,
        "palm_size_px": ROI_SZ,
        "pos_tolerance_px": POS_TOL_PX,
        "angle_tolerance_deg": ANG_TOL_DEG,
        "valid_em_ids": [f"em_{i + 1:02d}" for i in range(N)],
        "alignments": gt_alignments,
    }
    (TASK_DIR / "tests" / "ground_truth.json").write_text(json.dumps(gt_doc, indent=2) + "\n", encoding="utf-8")

    # Write static solution/solve.sh (single-quoted here-doc compatible with audit_asset_identity & check_verifier_robustness)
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

    # Write authoring/provenance.json
    prov_doc = {
        "task_id": "bio-clem-organelles-001",
        "source_dataset": "HHMI Janelia OpenOrganelle jrc_cos7-11",
        "doi": "10.25378/janelia.13123385",
        "license": "CC-BY-4.0",
        "s3_zarr_root": "s3://janelia-cosem-datasets/jrc_cos7-11/jrc_cos7-11.zarr/recon-1",
        "channels": {
            "em": "em/fibsem-uint8/s1 (16 nm isotropic)",
            "mito_palm": "lm/mito_palm (26 x 52 x 26 nm, uint16)",
            "er_palm": "lm/er_palm (26 x 52 x 26 nm, uint16)",
        },
        "build_params": {
            "num_samples": N,
            "geometry_rng": "unseeded_os_entropy" if seed is None else f"seeded({seed})",
            "dither_rng": "separate_unseeded_os_entropy",
            "em_sz": EM_SZ,
            "roi_sz": ROI_SZ,
            "r_em_nm": R_EM_NM,
            "r_roi_nm": R_ROI_NM,
            "scale_jit": SCALE_JIT,
            "sig_em": list(SIG_EM),
            "sig_palm": list(SIG_PALM),
            "dith_em": DITH_EM,
            "dith_palm": DITH_PALM,
            "transform_convention": "flip_first_then_cw_rotate",
            "pos_tol_px": POS_TOL_PX,
            "angle_tol_deg": ANG_TOL_DEG,
            "min_2d_spacing_um": round(min_dist_pool_nm / 1000.0, 3),
        },
        "items": prov_items,
    }
    (TASK_DIR / "authoring" / "provenance.json").write_text(json.dumps(prov_doc, indent=2) + "\n", encoding="utf-8")

    # Save offline same-modality EM sub-ROIs + exact GT visual audit sheet in scratch dir (NOT in git!)
    if save_overlay_dir is not None:
        save_overlay_dir.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(
            save_overlay_dir / f"bio_clem_n{N}_em_subrois.npz",
            **em_sub_by_palm,
        )
        rows = []
        for pid in [f"palm_{i + 1:02d}" for i in range(N)]:
            g = gt_alignments[pid]
            eid = g["em_id"]
            em_b = cv2.cvtColor(cv2.imread(str(em_dir / f"{eid}.png"), cv2.IMREAD_GRAYSCALE), cv2.COLOR_GRAY2BGR)
            r_b = cv2.imread(str(palm_dir / f"{pid}.png"), cv2.IMREAD_COLOR)

            # EXACT FORWARD TRANSFORM FROM instruction.md:
            # Step 1: horizontal flip FIRST if flip == True
            step1 = cv2.flip(r_b, 1) if g["flip"] else r_b.copy()
            # Step 2: rotate CLOCKWISE by angle_deg (-angle_deg in cv2 CCW convention)
            Mat = cv2.getRotationMatrix2D((cr, cr), -g["angle_deg"], 1.0)
            step2 = cv2.warpAffine(step1, Mat, (ROI_SZ, ROI_SZ), flags=cv2.INTER_LINEAR)
            # Step 3: scale by scale_px and overlay at (cx, cy)
            new_sz = max(16, int(round(ROI_SZ * g["scale_px"])))
            step3 = cv2.resize(step2, (new_sz, new_sz), interpolation=cv2.INTER_AREA)
            target_R = Rr_out * g["scale_px"]
            ov = em_b.copy()
            cx, cy = g["center"]
            x0 = int(round(cx - new_sz / 2.0))
            y0 = int(round(cy - new_sz / 2.0))
            yyv, xxv = np.mgrid[:new_sz, :new_sz]
            mv = np.hypot(yyv - (new_sz - 1) / 2.0, xxv - (new_sz - 1) / 2.0) <= target_R
            for dy_i in range(new_sz):
                ey = y0 + dy_i
                if not (0 <= ey < EM_SZ):
                    continue
                for dx_i in range(new_sz):
                    ex = x0 + dx_i
                    if 0 <= ex < EM_SZ and mv[dy_i, dx_i]:
                        ov[ey, ex] = np.clip(0.62 * ov[ey, ex] + 0.72 * step3[dy_i, dx_i], 0, 255).astype(np.uint8)
            cv2.circle(ov, (int(round(cx)), int(round(cy))), int(round(target_R)), (0, 255, 255), 1, cv2.LINE_AA)

            r_pad = np.zeros_like(em_b)
            off = (EM_SZ - ROI_SZ) // 2
            r_pad[off:off + ROI_SZ, off:off + ROI_SZ] = r_b
            cv2.putText(em_b, f"{eid} ({g['src_tag'][:7]})", (4, 15), cv2.FONT_HERSHEY_SIMPLEX, 0.36, (0, 255, 255), 1)
            cv2.putText(
                r_pad,
                f"{pid} fl={int(g['flip'])} th={g['angle_deg']:.0f}",
                (4, 15),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.36,
                (0, 255, 255),
                1,
            )
            cv2.putText(ov, f"GT c=({cx:.0f},{cy:.0f})", (4, 15), cv2.FONT_HERSHEY_SIMPLEX, 0.36, (0, 255, 255), 1)
            rows.append(np.hstack([em_b, r_pad, ov]))

        grid = []
        for i in range(0, len(rows), 2):
            a = rows[i]
            b = rows[i + 1] if i + 1 < len(rows) else np.zeros_like(a)
            grid.append(np.hstack([a, np.full((a.shape[0], 6, 3), 65, np.uint8), b]))
        sheet_p = save_overlay_dir / f"bio_clem_final{N}_verify.jpg"
        cv2.imwrite(str(sheet_p), np.vstack(grid), [cv2.IMWRITE_JPEG_QUALITY, 94])
        print(f"Saved exact-convention visual verification collage: {sheet_p}")

    total_kb = sum(p.stat().st_size for p in (TASK_DIR / "environment" / "assets").rglob("*") if p.is_file()) / 1024.0
    print(f"Built bio-clem-organelles-001 (N={N}) cleanly! Total assets size = {total_kb:.1f} KiB")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--pool-dir", type=pathlib.Path, default=DEFAULT_POOL_DIR)
    ap.add_argument("--num-samples", type=int, default=16, choices=[16, 20])
    ap.add_argument("--save-overlay-dir", type=pathlib.Path, default=None)
    ap.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Optional seed for geometry/shuffling only (default: unseeded OS entropy); dither always uses a separate unseeded generator.",
    )
    args = ap.parse_args()
    build_task(args.pool_dir, num_samples=args.num_samples, save_overlay_dir=args.save_overlay_dir, seed=args.seed)
