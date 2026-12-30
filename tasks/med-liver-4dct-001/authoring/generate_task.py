#!/usr/bin/env python3
"""Deterministic, zero-memory-amplification generator for med-liver-4dct-001.

Streams one WAW-TACE (CC-BY-4.0, Zenodo 10.5281/zenodo.12741586) patient volume
at a time from local NIfTI source files, renders 4 clinical cases x 4 shuffled
dynamic contrast phases = 16 lossless 768x384 grayscale PNG bi-level 3D axial
strips (`case_01/view_A.png`..`case_04/view_D.png`, metadata-stripped), and writes
`tests/gt.json`, `solution/solve.sh`, and `authoring/generation_manifest.json`.
"""

from __future__ import annotations

import argparse
import gc
import json
import shutil
from pathlib import Path
from typing import Any, cast

import cv2
import nibabel as nib
import numpy as np
from nibabel.nifti1 import Nifti1Image
from PIL import Image
from scipy.ndimage import gaussian_filter

# Objective pre-registered cohort from WAW-TACE (CC-BY-4.0):
# First 4 ascending patient IDs meeting all clinical/geometric criteria: complete 4-phase CT
# (phase0..3), 0 dataset QA problems/repeats, solitary clinical LI-RADS 5 HCC (lesions_number == 1,
# lesion1_LIRADS == 5), manual 3D tumor mask on portal_venous (phase2), max slice thickness <= 2.5 mm,
# and longest axial mask diameter in [25.0, 48.0] mm. Naturally yields an exact 2 left / 2 right split
# (P23 left, P58 right, P66 left, P67 right).
COHORT_PATIENTS: list[int] = [23, 58, 66, 67]
CLINICAL_LOBE: dict[int, str] = {
    23: "left",
    58: "right",
    66: "left",
    67: "right",
}

PHASE_KEYS: list[str] = ["phase0", "phase1", "phase2", "phase3"]
PHASE_NAMES: dict[str, str] = {
    "phase0": "non_contrast",
    "phase1": "arterial",
    "phase2": "portal_venous",
    "phase3": "delayed",
}
VIEWS: list[str] = ["A", "B", "C", "D"]

N_LEVELS: int = 2
STEP_MM: float = 24.0  # Left panel = tumor axial level; Right panel = 24.0 mm caudal vascular context
SLAB_MM: float = 5.0
PANEL_SIZE: int = 384
STRIP_WIDTH: int = PANEL_SIZE * N_LEVELS  # 768
STRIP_HEIGHT: int = PANEL_SIZE  # 384
FOV_R: int = 178
TARGET_MM_PER_PX: float = 1.08
SEED: int = 20261230


def extract_bilevel_slab(
    vol: np.ndarray,
    affine: np.ndarray,
    z_levels_world: list[float],
) -> tuple[np.ndarray, np.ndarray, bool]:
    """Sample 2 physical 5.0 mm axial slabs at explicit cranial->caudal world Z levels."""
    nx, ny, nz = vol.shape
    a22 = float(affine[2, 2])
    a23 = float(affine[2, 3])
    sub = np.linspace(-SLAB_MM / 2.0, SLAB_MM / 2.0, 5)
    z_worlds = np.array(z_levels_world, dtype=np.float64)
    z_vox = (z_worlds - a23) / a22
    out = np.zeros((len(z_levels_world), nx, ny), dtype=np.float32)
    clamped = False
    for i, zw in enumerate(z_worlds):
        acc = np.zeros((nx, ny), dtype=np.float32)
        for s in sub:
            kz = (float(zw) + float(s) - a23) / a22
            if kz < 0.0 or kz > float(nz - 1):
                clamped = True
            kz_c = float(np.clip(kz, 0.0, float(nz - 1)))
            k0 = int(np.floor(kz_c))
            k1 = min(k0 + 1, nz - 1)
            w = kz_c - float(k0)
            acc += (1.0 - w) * vol[:, :, k0] + w * vol[:, :, k1]
        out[i] = acc / float(len(sub))
    return out, z_vox, clamped


def warp_strip_hu(
    slab_hu: np.ndarray,
    mask_slab: np.ndarray | None,
    px_mm: float,
    rng: np.random.Generator,
) -> tuple[np.ndarray, np.ndarray, np.ndarray | None, dict[str, float]]:
    """Center body, normalize physical scale + random pure SO(2) rotation, strip CT table."""
    nf, nx, ny = slab_hu.shape
    bxs: list[float] = []
    bys: list[float] = []
    for s in slab_hu:
        bw = (s > -300.0).astype(np.uint8)
        nlab, _, stats, cents = cv2.connectedComponentsWithStats(bw)
        if nlab > 1:
            best = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
            bxs.append(float(cents[best][0]))
            bys.append(float(cents[best][1]))
    cx_row = float(np.median(bys)) if bys else nx / 2.0
    cy_col = float(np.median(bxs)) if bxs else ny / 2.0

    scale_jit = float(rng.uniform(0.94, 1.06))
    scale = px_mm / (TARGET_MM_PER_PX * scale_jit)
    angle_deg = float(rng.uniform(0.0, 360.0))
    dx = float(rng.uniform(-7.0, 7.0))
    dy = float(rng.uniform(-7.0, 7.0))

    rot_cx = float(nx - 1) - cx_row
    rot_cy = float(ny - 1) - cy_col
    mat = cv2.getRotationMatrix2D((rot_cx, rot_cy), angle_deg, scale)
    mat[0, 2] += (PANEL_SIZE / 2.0 - rot_cx) + dx
    mat[1, 2] += (PANEL_SIZE / 2.0 - rot_cy) + dy

    # Matched physical PSF pre-filter (sigma = 0.55 mm) eliminates scanner lattice aliasing
    sig_px = max(0.35, 0.55 / px_mm)
    warped = np.zeros((nf, PANEL_SIZE, PANEL_SIZE), dtype=np.float32)
    wmask = (
        np.zeros((nf, PANEL_SIZE, PANEL_SIZE), dtype=np.uint8) if mask_slab is not None else None
    )

    for i in range(nf):
        # Standard unflipped radiological axial view (inferior -> superior)
        sl_rad = slab_hu[i].T[::-1, ::-1]
        sl_smooth = gaussian_filter(sl_rad, sigma=sig_px)
        warped[i] = cv2.warpAffine(
            sl_smooth,
            mat,
            (PANEL_SIZE, PANEL_SIZE),
            flags=cv2.INTER_CUBIC,
            borderMode=cv2.BORDER_CONSTANT,
            borderValue=-1000.0,
        )
        if mask_slab is not None and wmask is not None:
            msl_rad = mask_slab[i].T[::-1, ::-1].astype(np.float32)
            wm = cv2.warpAffine(
                msl_rad,
                mat,
                (PANEL_SIZE, PANEL_SIZE),
                flags=cv2.INTER_NEAREST,
                borderMode=cv2.BORDER_CONSTANT,
                borderValue=0.0,
            )
            wmask[i] = (wm > 0.5).astype(np.uint8)

    yy, xx = np.ogrid[:PANEL_SIZE, :PANEL_SIZE]
    circ = ((xx - PANEL_SIZE / 2.0) ** 2 + (yy - PANEL_SIZE / 2.0) ** 2) <= float(FOV_R**2)
    kernel = np.ones((7, 7), np.uint8)
    for i in range(nf):
        bw = ((warped[i] > -350.0) & circ).astype(np.uint8)
        nlab, labels, stats, _ = cv2.connectedComponentsWithStats(bw)
        keep = np.zeros_like(bw, dtype=bool)
        for lab in range(1, nlab):
            if int(stats[lab, cv2.CC_STAT_AREA]) >= 1500:
                keep |= labels == lab
        keep_dil = cv2.dilate(keep.astype(np.uint8), kernel) > 0
        warped[i][~(keep_dil & circ)] = -1000.0

    body_mask = (warped > -200.0) & circ[None, :, :]
    meta = {
        "angle_deg": round(angle_deg, 2),
        "scale_jitter": round(scale_jit, 4),
        "dx": round(dx, 2),
        "dy": round(dy, 2),
    }
    return warped, body_mask, wmask, meta


def window_strip_u8(
    warped_hu: np.ndarray,
    body_mask: np.ndarray,
    rng: np.random.Generator,
) -> tuple[np.ndarray, dict[str, float]]:
    """Apply wide soft-tissue-anchored clinical CT windowing (defeats histogram & entropy shortcuts)."""
    st_mask = body_mask & (warped_hu > -120.0) & (warped_hu < 220.0)
    ref_hu = (
        float(np.percentile(warped_hu[st_mask], 60.0))
        if int(st_mask.sum()) > 500
        else float(np.median(warped_hu[body_mask]))
    )
    wl = ref_hu + float(rng.uniform(-42.0, 42.0))
    ww = float(rng.uniform(220.0, 520.0))
    gamma = float(rng.uniform(0.72, 1.32))
    u = np.clip((warped_hu - (wl - ww / 2.0)) / ww, 0.0, 1.0)
    u = np.power(u, gamma)
    q = np.zeros_like(warped_hu)
    q[body_mask] = (0.04 + 0.96 * u[body_mask]) * 255.0
    vol_u8 = np.clip(np.round(q), 0, 255).astype(np.uint8)
    return vol_u8, {"wl": round(wl, 1), "ww": round(ww, 1), "gamma": round(gamma, 3)}


def _is_cyclic_shift(row: list[str]) -> bool:
    """Return True iff row is a cyclic shift (+1 or -1 mod 4) of A-B-C-D (dihedral D4)."""
    steps = {(ord(row[i + 1]) - ord(row[i])) % 4 for i in range(3)}
    return steps == {1} or steps == {3}


def _non_cyclic_latin_permutations(rng: np.random.Generator, n_cases: int) -> list[list[str]]:
    """Sample a 4-row Latin square with ZERO cyclic/dihedral (D4) rows."""
    base = [
        ["B", "D", "A", "C"],
        ["C", "A", "D", "B"],
        ["A", "C", "B", "D"],
        ["D", "B", "C", "A"],
    ]
    assert n_cases == len(base)
    for _ in range(500):
        sym_map = dict(zip(VIEWS, [str(v) for v in rng.permutation(VIEWS)], strict=True))
        mapped = [[sym_map[v] for v in row] for row in base]
        if any(_is_cyclic_shift(r) for r in mapped):
            continue
        order = [int(i) for i in rng.permutation(n_cases)]
        rows = [mapped[i] for i in order]
        for col in range(4):
            assert len({rows[r][col] for r in range(4)}) == 4
        assert all(not _is_cyclic_shift(r) for r in rows)
        return rows
    raise RuntimeError("Failed to construct non-cyclic Latin square")


def save_clean_png(strip_u8: np.ndarray, out_png: Path) -> None:
    """Save lossless grayscale PNG with zero text chunks or EXIF metadata."""
    out_png.parent.mkdir(parents=True, exist_ok=True)
    img = Image.fromarray(strip_u8, mode="L")
    img.save(out_png, format="PNG", optimize=True)


def generate(nii_dir: Path, task_dir: Path) -> None:
    """Generate 4 cases x 4 shuffled bi-level 3D strips (16 PNGs), gt.json, solve.sh, manifest."""
    rng = np.random.default_rng(SEED)
    shuffled_pids = [int(p) for p in rng.permutation(COHORT_PATIENTS)]
    lobes_seq = [CLINICAL_LOBE[p] for p in shuffled_pids]
    # Guard against strictly alternating label sequences (e.g., [R, L, R, L])
    assert not (lobes_seq[0] == lobes_seq[2] and lobes_seq[1] == lobes_seq[3])
    view_perms = _non_cyclic_latin_permutations(rng, len(shuffled_pids))

    assets_dir = task_dir / "environment" / "assets"
    cases_dir = assets_dir / "cases"
    if cases_dir.exists():
        shutil.rmtree(cases_dir)
    cases_dir.mkdir(parents=True, exist_ok=True)

    tests_dir = task_dir / "tests"
    tests_dir.mkdir(parents=True, exist_ok=True)
    sol_dir = task_dir / "solution"
    sol_dir.mkdir(parents=True, exist_ok=True)
    auth_dir = task_dir / "authoring"
    auth_dir.mkdir(parents=True, exist_ok=True)

    gt_cases: dict[str, Any] = {}
    oracle_cases: dict[str, Any] = {}
    manifest_cases: list[dict[str, Any]] = []

    for idx, pid in enumerate(shuffled_pids, start=1):
        case_id = f"case_{idx:02d}"
        m_img = cast(Nifti1Image, nib.load(str(nii_dir / f"{pid}_phase2_mask.nii.gz")))
        m_vol = np.asarray(m_img.dataobj, dtype=np.uint8)
        m_aff = np.asarray(m_img.affine, dtype=np.float64)
        coords = np.argwhere(m_vol > 0)
        wc = m_aff @ np.array([*coords.mean(axis=0), 1.0])
        z_tum_center = float(wc[2])

        # Uniform bi-level anatomy across all 4 cases:
        # Left slab (panel 0) = solitary HCC level; Right slab (panel 1) = 24.0 mm caudal vascular context
        base_levels = [z_tum_center, z_tum_center - STEP_MM]
        vperm = view_perms[idx - 1]
        phase_to_view = {PHASE_NAMES[ph]: vperm[i] for i, ph in enumerate(PHASE_KEYS)}

        case_bytes = 0
        tumor_area_px = 0
        phase_meta: dict[str, Any] = {}

        for i_ph, ph in enumerate(PHASE_KEYS):
            img = cast(Nifti1Image, nib.load(str(nii_dir / f"{pid}_{ph}.nii.gz")))
            vol = np.asarray(img.dataobj, dtype=np.float32)
            aff = np.asarray(img.affine, dtype=np.float64)
            px_mm = float(img.header.get_zooms()[0])

            z_jit = float(rng.uniform(-1.5, 1.5)) if ph == "phase2" else float(rng.uniform(-3.5, 3.5))
            z_levels = [z + z_jit for z in base_levels]
            slab_hu, _, clamped = extract_bilevel_slab(vol, aff, z_levels)
            if clamped:
                raise RuntimeError(f"Unexpected Z clamping on P{pid} {ph}: {z_levels}")

            mslab: np.ndarray | None = None
            if ph == "phase2":
                mslab_f, _, _ = extract_bilevel_slab(m_vol.astype(np.float32), m_aff, z_levels)
                mslab = (mslab_f > 0.25).astype(np.uint8)

            warped_hu, body_mask, wmask, gmeta = warp_strip_hu(slab_hu, mslab, px_mm, rng)
            vol_u8, wmeta = window_strip_u8(warped_hu, body_mask, rng)

            strip_u8 = np.concatenate([vol_u8[0], vol_u8[1]], axis=1)
            assert strip_u8.shape == (STRIP_HEIGHT, STRIP_WIDTH)

            view_id = vperm[i_ph]
            out_png = cases_dir / case_id / f"view_{view_id}.png"
            save_clean_png(strip_u8, out_png)
            case_bytes += out_png.stat().st_size

            if ph == "phase2" and wmask is not None:
                tumor_area_px = int((wmask[0] > 0).sum())
                if tumor_area_px < 400:
                    raise RuntimeError(f"Tumor mask too small on P{pid}: {tumor_area_px}")

            phase_meta[PHASE_NAMES[ph]] = {
                "view": view_id,
                "z_levels_world_mm": [round(z, 2) for z in z_levels],
                **gmeta,
                **wmeta,
            }
            del img, vol, slab_hu, warped_hu, body_mask, vol_u8, strip_u8
            gc.collect()

        lobe = CLINICAL_LOBE[pid]
        gt_cases[case_id] = {
            "phase_order": phase_to_view,
            "lesion_lobe": lobe,
        }
        oracle_cases[case_id] = {
            "phase_order": phase_to_view,
            "lesion_lobe": lobe,
        }
        manifest_cases.append(
            {
                "case_id": case_id,
                "source_patient_id": pid,
                "png_total_bytes": case_bytes,
                "phase_order": phase_to_view,
                "lesion_lobe": lobe,
                "tumor_area_px": tumor_area_px,
                "phases": phase_meta,
            }
        )
        print(
            f"{case_id} (P{pid:3d}): {case_bytes / 1024:.1f} KiB | "
            f"order={phase_to_view} | lobe={lobe:5s} | area={tumor_area_px}px"
        )
        del m_img, m_vol
        gc.collect()

    (tests_dir / "gt.json").write_text(
        json.dumps({"task_id": "med-liver-4dct-001", "cases": gt_cases}, indent=2) + "\n",
        encoding="utf-8",
    )

    solve_payload = json.dumps({"cases": oracle_cases}, indent=2)
    solve_sh = sol_dir / "solve.sh"
    solve_sh.write_text(
        "#!/usr/bin/env bash\n"
        "set -euo pipefail\n\n"
        'WORKSPACE_DIR="${VLE_WORKSPACE_DIR:-/workspace}"\n'
        'mkdir -p "$WORKSPACE_DIR"\n'
        "cat <<'EOF' > \"$WORKSPACE_DIR/answer.json\"\n"
        f"{solve_payload}\n"
        "EOF\n",
        encoding="utf-8",
    )
    solve_sh.chmod(0o755)

    (auth_dir / "generation_manifest.json").write_text(
        json.dumps(
            {
                "task_id": "med-liver-4dct-001",
                "source_dataset": "WAW-TACE (CC-BY-4.0, Zenodo 10.5281/zenodo.12741586)",
                "seed": SEED,
                "n_levels": N_LEVELS,
                "step_mm": STEP_MM,
                "slab_mm": SLAB_MM,
                "image_resolution": f"{STRIP_WIDTH}x{STRIP_HEIGHT}",
                "image_count": len(shuffled_pids) * len(VIEWS),
                "cases": manifest_cases,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    total_mib = sum(p.stat().st_size for p in cases_dir.rglob("*.png")) / (1024 * 1024)
    print(f"\nGenerated {len(shuffled_pids)} cases ({len(shuffled_pids) * 4} PNGs) | Total size: {total_mib:.2f} MiB")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--nii-dir",
        type=Path,
        default=Path("./waw_tace_nii"),
        help="Directory holding WAW-TACE NIfTI volumes (<pid>_phase{0..3}.nii.gz + _phase2_mask.nii.gz).",
    )
    parser.add_argument(
        "--task-dir",
        type=Path,
        default=Path(__file__).resolve().parents[1],
        help="Target Harbor task directory.",
    )
    args = parser.parse_args()
    generate(args.nii_dir, args.task_dir)


if __name__ == "__main__":
    main()
