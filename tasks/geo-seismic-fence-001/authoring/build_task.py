#!/usr/bin/env python3
"""Deterministic builder for geo-seismic-fence-001 (B2_L96_G20_dt28 geometry).

Constructs 12 non-adjacent 96x96x128 crustal seismic blocks from the public
Parihaka-3D survey (Taranaki Basin, New Zealand; NZP&M Crown Copyright open
reproduction with attribution; processed amplitude array redistributed under
CC-BY-4.0 by AdaSemSeg, Saha & Whitaker 2025).

Selection rule (100% pre-registered, zero solver-score filtering):
  - Fixed depth window: t in [100, 228) -> block height B_T=128, target mid-depth t*=64
  - Regular non-overlapping (r, c) coarse grid with stride S_XY=128 across (x, y) (4x6 = 24 cells)
  - Checkerboard parity (r + c) % 2 == 0 (12 strictly non-adjacent cubes)
  - Centered lateral sub-block inside each 128x128 cell: B_XY=96 (offset +16 on x and y;
    >= 160-voxel axial rock separation, >= 32-voxel diagonal clearance, zero shared faces/edges)
  - Quality filter: clipping fraction (val==0 or 255) < 0.25 and std > 10.0 (12 of 12 kept; 0 dropped)
  - Target interior slice: [20:76, 20:76, 64] (G=20 voxel blind margin on all 4 sides, 56x56 native 1:1)
  - Off-depth decoy per block: [20:76, 20:76, 64 +/- 28] (random sign per block, shuffled into flat pool)

Reproduce source array:
  Obtain `Parihaka/parihaka_facies_train_images.npy` from HuggingFace dataset
  `Surojit-Utah/adasemseg-seismic-facies-datasets` (CC-BY-4.0; labels file is NOT used),
  then run: `python3 authoring/build_task.py --src-npy /path/to/parihaka_facies_train_images.npy`
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

TASK_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = TASK_DIR / "environment" / "assets"
TESTS_DIR = TASK_DIR / "tests"
AUTHORING_DIR = TASK_DIR / "authoring"

DEFAULT_SRC_NPY = Path(os.environ.get("PARIHAKA_NPY", "/Volumes/SSD/tmp/vle_task11/seismic/parihaka_seismic.npy"))

# Pre-registered geometric parameters (B2_L96_G20_dt28)
T0 = 100
S_XY = 128  # coarse checkerboard cell stride
B_XY = 96  # lateral fence width (x and y in 0..95)
OFFSET_XY = (S_XY - B_XY) // 2  # 16 (centered in each 128x128 cell)
B_T = 128  # vertical depth window (t in 0..127)
TM = B_T // 2  # 64
G = 20  # blind rim on all 4 sides -> 56x56 interior slice
DT_DECOY = 28
MAX_CLIP_FRAC = 0.25
MIN_STD = 10.0
SHUFFLE_SEED = 20261231

# Composite 2x2 fence canvas layout (lossless native 1:1 voxel placement, zero overlay on data)
PAD = 24
HEADER = 28
GAP_X = 48
GAP_Y = 40
CANVAS_W = PAD + B_XY + GAP_X + B_XY + PAD  # 288
CANVAS_H = PAD + HEADER + B_T + GAP_Y + HEADER + B_T + PAD  # 400

# Top-left (x, y) pixel coords of each 96x128 wall (width=96 lateral, height=128 depth t) inside fence_XX.png
PANEL_BOXES = {
    "N": (PAD, PAD + HEADER),  # (24, 52)   -> y=0,   horiz=x (0..95), vert=t (0..127)
    "S": (PAD + B_XY + GAP_X, PAD + HEADER),  # (168, 52)  -> y=95,  horiz=x (0..95), vert=t (0..127)
    "W": (PAD, PAD + HEADER + B_T + GAP_Y + HEADER),  # (24, 248)  -> x=0,   horiz=y (0..95), vert=t (0..127)
    "E": (PAD + B_XY + GAP_X, PAD + HEADER + B_T + GAP_Y + HEADER),  # (168, 248) -> x=95,  horiz=y (0..95), vert=t (0..127)
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def zscale_u8(arr: np.ndarray, mean_val: float | None = None, std_val: float | None = None) -> np.ndarray:
    a = arr.astype(np.float64)
    mu = float(a.mean()) if mean_val is None else mean_val
    sd = float(a.std()) if std_val is None else std_val
    z = (a - mu) / (sd + 1e-8)
    return np.clip(np.rint(128.0 + 48.0 * z), 0.0, 255.0).astype(np.uint8)


def load_font(size: int = 11) -> ImageFont.ImageFont | ImageFont.FreeTypeFont:
    for fp in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        "/System/Library/Fonts/Menlo.ttc",
        "/System/Library/Fonts/Helvetica.ttc",
    ):
        if Path(fp).is_file():
            try:
                return ImageFont.truetype(fp, size)
            except OSError:
                continue
    return ImageFont.load_default()


def render_fence_png(walls: dict[str, np.ndarray], font: ImageFont.ImageFont | ImageFont.FreeTypeFont) -> Image.Image:
    """Render 4 native 96x128 wall panels (row=t, col=lateral) on clean white canvas with external ticks."""
    canvas = Image.new("L", (CANVAS_W, CANVAS_H), 255)
    draw = ImageDraw.Draw(canvas)

    labels = {
        "N": "N (y=0, horiz=x)",
        "S": f"S (y={B_XY - 1}, horiz=x)",
        "W": "W (x=0, horiz=y)",
        "E": f"E (x={B_XY - 1}, horiz=y)",
    }

    for key, (px, py) in PANEL_BOXES.items():
        # Paste exact raw 1:1 uint8 panel transposed so rows = depth t (top=0, bottom=127), cols = lateral (0..95)
        panel_img = Image.fromarray(walls[key].T, mode="L")
        canvas.paste(panel_img, (px, py))

        # 1-pixel exterior border strictly outside panel data [px-1 .. px+B_XY, py-1 .. py+B_T]
        draw.rectangle([px - 1, py - 1, px + B_XY, py + B_T], outline=0, width=1)

        # Panel label strictly above top border
        draw.text((px, py - 18), labels[key], fill=0, font=font)

        # Exact 1-pixel external target-depth ticks strictly outside left and right borders at row = py + TM
        ty = py + TM
        draw.line([(px - 8, ty), (px - 2, ty)], fill=0, width=1)
        draw.line([(px + B_XY + 2, ty), (px + B_XY + 8, ty)], fill=0, width=1)
        draw.text((px - 22, ty - 6), "t*", fill=0, font=font)

    return canvas


def main() -> None:
    parser = argparse.ArgumentParser(description="Build geo-seismic-fence-001 assets and gt.json")
    parser.add_argument("--src-npy", type=Path, default=DEFAULT_SRC_NPY, help="Path to parihaka_facies_train_images.npy")
    args = parser.parse_args()

    src_npy: Path = args.src_npy
    if not src_npy.is_file():
        raise FileNotFoundError(f"Missing Parihaka volume at {src_npy}")

    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    TESTS_DIR.mkdir(parents=True, exist_ok=True)
    AUTHORING_DIR.mkdir(parents=True, exist_ok=True)

    for old in list(ASSETS_DIR.glob("*.png")):
        old.unlink()

    vol = np.load(src_npy)
    nx, ny, nt = vol.shape
    assert (nx, ny, nt) == (590, 782, 1006), f"Unexpected volume shape: {vol.shape}"

    blocks = []
    dropped = []
    for r, cell_x in enumerate(range(0, nx - S_XY + 1, S_XY)):
        for c, cell_y in enumerate(range(0, ny - S_XY + 1, S_XY)):
            if (r + c) % 2 != 0:
                continue
            x0 = cell_x + OFFSET_XY
            y0 = cell_y + OFFSET_XY
            cube = vol[x0 : x0 + B_XY, y0 : y0 + B_XY, T0 : T0 + B_T]
            clip_frac = float(np.mean((cube == 0) | (cube == 255)))
            std_val = float(cube.std())
            info = {
                "grid": [r, c],
                "cell_origin_xy": [cell_x, cell_y],
                "origin_xy": [x0, y0],
                "t_range": [T0, T0 + B_T],
                "clip_frac": round(clip_frac, 4),
                "std": round(std_val, 2),
            }
            if clip_frac < MAX_CLIP_FRAC and std_val > MIN_STD:
                blocks.append((info, cube))
            else:
                dropped.append(info)

    assert len(blocks) == 12, f"Expected 12 valid parity-0 blocks, got {len(blocks)}"

    rng = np.random.default_rng(SHUFFLE_SEED)
    block_order = rng.permutation(len(blocks))
    decoy_signs = rng.choice([-1, 1], size=len(blocks))

    candidate_records = []
    fence_records = []
    font = load_font(11)

    for fi, bi in enumerate(block_order):
        fence_id = f"fence_{fi + 1:02d}"
        info, cube = blocks[int(bi)]

        N_raw = cube[:, 0, :]
        S_raw = cube[:, B_XY - 1, :]
        W_raw = cube[0, :, :]
        E_raw = cube[B_XY - 1, :, :]
        assert np.array_equal(N_raw[0, :], W_raw[0, :])
        assert np.array_equal(N_raw[-1, :], E_raw[0, :])
        assert np.array_equal(S_raw[0, :], W_raw[-1, :])
        assert np.array_equal(S_raw[-1, :], E_raw[-1, :])

        all_walls = np.concatenate([N_raw.ravel(), S_raw.ravel(), W_raw.ravel(), E_raw.ravel()]).astype(np.float64)
        w_mu, w_sd = float(all_walls.mean()), float(all_walls.std())
        walls_u8 = {
            "N": zscale_u8(N_raw, w_mu, w_sd),
            "S": zscale_u8(S_raw, w_mu, w_sd),
            "W": zscale_u8(W_raw, w_mu, w_sd),
            "E": zscale_u8(E_raw, w_mu, w_sd),
        }

        fence_img = render_fence_png(walls_u8, font)
        fence_path = ASSETS_DIR / f"{fence_id}.png"
        fence_img.save(fence_path, format="PNG", optimize=True)

        # True interior slice (row = y, col = x so top=N, left=W)
        true_raw = cube[G : B_XY - G, G : B_XY - G, TM].T
        sgn = int(decoy_signs[fi])
        dec_t = TM + sgn * DT_DECOY
        dec_raw = cube[G : B_XY - G, G : B_XY - G, dec_t].T

        candidate_records.append({
            "kind": "true",
            "owner_fence": fence_id,
            "depth_local": TM,
            "depth_global": T0 + TM,
            "raw_clip_frac": round(float(np.mean((true_raw == 0) | (true_raw == 255))), 4),
            "pixels_u8": zscale_u8(true_raw),
            "origin_xy": info["origin_xy"],
        })
        candidate_records.append({
            "kind": "off_depth_decoy",
            "owner_fence": fence_id,
            "depth_local": dec_t,
            "depth_global": T0 + dec_t,
            "decoy_shift": sgn * DT_DECOY,
            "raw_clip_frac": round(float(np.mean((dec_raw == 0) | (dec_raw == 255))), 4),
            "pixels_u8": zscale_u8(dec_raw),
            "origin_xy": info["origin_xy"],
        })
        fence_records.append({
            "fence_id": fence_id,
            "block": info,
            "wall_mean": round(w_mu, 3),
            "wall_std": round(w_sd, 3),
            "decoy_shift": sgn * DT_DECOY,
            "png_sha256": sha256_file(fence_path),
        })

    letters = [chr(ord("A") + i) for i in range(len(candidate_records))]
    cand_order = rng.permutation(len(candidate_records))

    gt_mapping: dict[str, str] = {}
    cand_provenance = []
    for li, ci in enumerate(cand_order):
        slice_id = f"slice_{letters[li]}"
        rec = candidate_records[int(ci)]
        sp = ASSETS_DIR / f"{slice_id}.png"
        Image.fromarray(rec["pixels_u8"], mode="L").save(sp, format="PNG", optimize=True)
        if rec["kind"] == "true":
            gt_mapping[rec["owner_fence"]] = slice_id
        cand_provenance.append({
            "slice_id": slice_id,
            "kind": rec["kind"],
            "owner_fence": rec["owner_fence"],
            "depth_local": rec["depth_local"],
            "depth_global": rec["depth_global"],
            "raw_clip_frac": rec["raw_clip_frac"],
            "origin_xy": rec["origin_xy"],
            "png_sha256": sha256_file(sp),
        })

    gt_mapping = dict(sorted(gt_mapping.items()))
    gt_payload = {
        "mapping": gt_mapping,
        "fences": sorted(gt_mapping.keys()),
        "candidates": [f"slice_{ch}" for ch in letters],
    }
    (TESTS_DIR / "gt.json").write_text(json.dumps(gt_payload, indent=2) + "\n", encoding="utf-8")

    provenance = {
        "task_id": "geo-seismic-fence-001",
        "source_dataset": "Parihaka-3D (Taranaki Basin, New Zealand)",
        "raw_authority": "New Zealand Petroleum & Minerals (NZP&M), Crown Copyright open reproduction with attribution (https://www.nzpam.govt.nz/copyright/)",
        "processed_redistribution": "HuggingFace Surojit-Utah/adasemseg-seismic-facies-datasets (CC-BY-4.0, unlabeled amplitude array parihaka_facies_train_images.npy only; no facies labels used), Saha & Whitaker IEEE TGRS 2025 (arXiv:2501.16760)",
        "raw_npy_sha256": sha256_file(src_npy),
        "volume_shape": list(vol.shape),
        "parameters": {
            "t0": T0,
            "coarse_grid_stride_xy": S_XY,
            "block_size_xy": B_XY,
            "cell_center_offset_xy": OFFSET_XY,
            "block_size_t": B_T,
            "target_depth_local_tm": TM,
            "target_depth_global": T0 + TM,
            "blind_margin_G": G,
            "interior_slice_size": B_XY - 2 * G,
            "decoy_depth_shift_dt": DT_DECOY,
            "checkerboard_parity": 0,
            "max_clip_frac": MAX_CLIP_FRAC,
            "min_std": MIN_STD,
            "shuffle_seed": SHUFFLE_SEED,
        },
        "panel_boxes_xy": {k: [v[0], v[1], B_XY, B_T] for k, v in PANEL_BOXES.items()},
        "canvas_wh": [CANVAS_W, CANVAS_H],
        "dropped_blocks": dropped,
        "fences": fence_records,
        "candidates": cand_provenance,
        "gt_mapping": gt_mapping,
    }
    (AUTHORING_DIR / "provenance.json").write_text(json.dumps(provenance, indent=2) + "\n", encoding="utf-8")

    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    decoy_by_owner = {r["owner_fence"]: r["slice_id"] for r in cand_provenance if r["kind"] == "off_depth_decoy"}
    fig, axes = plt.subplots(12, 3, figsize=(9.5, 31), gridspec_kw={"width_ratios": [1.8, 1.0, 1.0]})
    for idx, f_rec in enumerate(fence_records):
        fid = f_rec["fence_id"]
        tid = gt_mapping[fid]
        did = decoy_by_owner[fid]
        f_im = np.array(Image.open(ASSETS_DIR / f"{fid}.png"))
        t_im = np.array(Image.open(ASSETS_DIR / f"{tid}.png"))
        d_im = np.array(Image.open(ASSETS_DIR / f"{did}.png"))
        axes[idx, 0].imshow(f_im, cmap="gray", vmin=0, vmax=255)
        axes[idx, 0].set_title(f"{fid} grid={f_rec['block']['grid']} clip={f_rec['block']['clip_frac']}", fontsize=9)
        axes[idx, 1].imshow(t_im, cmap="gray", vmin=0, vmax=255)
        axes[idx, 1].set_title(f"TRUE {tid} (t*={TM})", fontsize=9)
        axes[idx, 2].imshow(d_im, cmap="gray", vmin=0, vmax=255)
        axes[idx, 2].set_title(f"DECOY {did} (t*={TM + f_rec['decoy_shift']:+d})", fontsize=9)
        for col in range(3):
            axes[idx, col].axis("off")
    plt.tight_layout()
    sheet_path = AUTHORING_DIR / "key_frames_sheet.jpg"
    plt.savefig(sheet_path, dpi=110, format="jpeg", pil_kwargs={"quality": 88})
    plt.close()

    total_bytes = sum(p.stat().st_size for p in ASSETS_DIR.glob("*.png"))
    print(f"Built geo-seismic-fence-001 (B2_L96_G20_dt28): {len(fence_records)} fences + {len(cand_provenance)} slices = {total_bytes/1024:.1f} KiB")
    print(f"Dropped blocks: {dropped}")
    print(f"GT mapping: {gt_mapping}")
    print(f"Saved {sheet_path}")


if __name__ == "__main__":
    main()
