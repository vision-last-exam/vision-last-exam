#!/usr/bin/env python3
"""Independent PIL-based 3-section sub-FOV overlay verifier for med-histology-stack-001.

Applies the exact two-step recipe (PIL.ImageOps.mirror + PIL.Image.rotate) with
rotated-corner alpha masking (zero white-corner artifacts), and renders ref+mid,
ref+ihc, mid+ihc direct overlap, and wrong-chirality controls.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageOps

TASK_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = TASK_DIR / "environment" / "assets"
GT_PATH = TASK_DIR / "tests" / "gt.json"
MANIFEST_PATH = TASK_DIR / "authoring" / "selection_manifest.json"


def align_pil_masked(img: Image.Image, chirality: str, ccw_deg: float) -> tuple[Image.Image, np.ndarray]:
    step1 = ImageOps.mirror(img) if chirality == "flipped" else img
    rot_im = step1.rotate(ccw_deg, resample=Image.Resampling.BICUBIC, fillcolor=(255, 255, 255))
    mask_im = Image.new("L", img.size, 255).rotate(ccw_deg, resample=Image.Resampling.NEAREST, fillcolor=0)
    return rot_im, np.asarray(mask_im, dtype=np.uint8) > 127


def paste_blend_masked(
    ref_im: Image.Image,
    sub_im: Image.Image,
    sub_mask: np.ndarray,
    dx_um: float,
    dy_um: float,
    um_per_px: float,
    outline: tuple[int, int, int] = (0, 255, 0),
) -> Image.Image:
    rw, rh = ref_im.size
    sw, sh = sub_im.size
    cx = int(round(rw / 2.0 + dx_um / um_per_px))
    cy = int(round(rh / 2.0 + dy_um / um_per_px))
    x0, y0 = cx - sw // 2, cy - sh // 2
    base = np.asarray(ref_im, dtype=np.float32).copy()
    sub = np.asarray(sub_im, dtype=np.float32)
    bx0, by0 = max(0, x0), max(0, y0)
    bx1, by1 = min(rw, x0 + sw), min(rh, y0 + sh)
    sx0, sy0 = bx0 - x0, by0 - y0
    sx1, sy1 = sx0 + (bx1 - bx0), sy0 + (by1 - by0)
    if bx1 > bx0 and by1 > by0:
        m = sub_mask[sy0:sy1, sx0:sx1]
        dst_view = base[by0:by1, bx0:bx1]
        dst_view[m] = 0.5 * dst_view[m] + 0.5 * sub[sy0:sy1, sx0:sx1][m]
    out = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8))
    dr = ImageDraw.Draw(out)
    dr.rectangle([x0, y0, x0 + sw, y0 + sh], outline=outline, width=2)
    return out


def blend_pair_on_ref(
    size_hw: tuple[int, int],
    mid_im: Image.Image,
    mid_mask: np.ndarray,
    mdx_um: float,
    mdy_um: float,
    ihc_im: Image.Image,
    ihc_mask: np.ndarray,
    idx_um: float,
    idy_um: float,
    um_per_px: float,
) -> Image.Image:
    rh, rw = size_hw
    canvas = np.full((rh, rw, 3), 240.0, dtype=np.float32)
    wt = np.zeros((rh, rw), dtype=np.float32)
    for im, mask, dx_um, dy_um in ((mid_im, mid_mask, mdx_um, mdy_um), (ihc_im, ihc_mask, idx_um, idy_um)):
        sw, sh = im.size
        cx = int(round(rw / 2.0 + dx_um / um_per_px))
        cy = int(round(rh / 2.0 + dy_um / um_per_px))
        x0, y0 = cx - sw // 2, cy - sh // 2
        bx0, by0 = max(0, x0), max(0, y0)
        bx1, by1 = min(rw, x0 + sw), min(rh, y0 + sh)
        sx0, sy0 = bx0 - x0, by0 - y0
        sx1, sy1 = sx0 + (bx1 - bx0), sy0 + (by1 - by0)
        if bx1 > bx0 and by1 > by0:
            m = mask[sy0:sy1, sx0:sx1]
            sub = np.asarray(im, dtype=np.float32)[sy0:sy1, sx0:sx1]
            view_c = canvas[by0:by1, bx0:bx1]
            view_w = wt[by0:by1, bx0:bx1]
            view_c[m] = np.where(view_w[m, None] > 0, 0.5 * view_c[m] + 0.5 * sub[m], sub[m])
            view_w[m] += 1.0
    return Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=Path("/Volumes/SSD/tmp/vle_task5/overlay_stack_v1.png"))
    args = ap.parse_args()

    gt = json.loads(GT_PATH.read_text(encoding="utf-8"))
    man = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    um_per_px = float(man["pixel_spacing_um"])
    mid_off = {str(r["ref_id"]): r["total_offset_incl_loo_um"] for r in man["mid_assets"]}
    ihc_off = {str(r["ref_id"]): r["total_offset_incl_loo_um"] for r in man["ihc_assets"]}
    ref_ids: list[str] = list(gt["ref_ids"])
    gmap: dict[str, dict[str, str | float | int]] = gt["ground_truth"]

    sz = 240
    cols = 8
    canvas = Image.new("RGB", (sz * cols, sz * len(ref_ids)), (18, 18, 18))
    draw = ImageDraw.Draw(canvas)

    for r, rid in enumerate(ref_ids):
        e = gmap[rid]
        mid_id, mid_ch, mid_ang = str(e["mid_id"]), str(e["mid_chirality"]), float(e["mid_ccw_deg"])
        ihc_id, ihc_ch, ihc_ang = str(e["ihc_id"]), str(e["ihc_chirality"]), float(e["ihc_ccw_deg"])
        ref_im = Image.open(ASSETS_DIR / "ref" / f"{rid}.png").convert("RGB")
        mid_im = Image.open(ASSETS_DIR / "mid" / f"{mid_id}.png").convert("RGB")
        ihc_im = Image.open(ASSETS_DIR / "ihc" / f"{ihc_id}.png").convert("RGB")

        mid_gt, mid_gm = align_pil_masked(mid_im, mid_ch, mid_ang)
        mid_bad, mid_bm = align_pil_masked(mid_im, "unflipped" if mid_ch == "flipped" else "flipped", mid_ang)
        ihc_gt, ihc_gm = align_pil_masked(ihc_im, ihc_ch, ihc_ang)
        ihc_bad, ihc_bm = align_pil_masked(ihc_im, "unflipped" if ihc_ch == "flipped" else "flipped", ihc_ang)
        mdx, mdy = float(mid_off[rid][0]), float(mid_off[rid][1])
        idx, idy = float(ihc_off[rid][0]), float(ihc_off[rid][1])

        panels = [
            (f"{rid} (480um S6)", ref_im, (255, 255, 255)),
            (f"{mid_id} raw (320um)", mid_im, (255, 220, 120)),
            (f"ref+mid {mid_ch[0].upper()} {mid_ang:.1f}d", paste_blend_masked(ref_im, mid_gt, mid_gm, mdx, mdy, um_per_px), (120, 255, 140)),
            ("ctrl bad-flip mid", paste_blend_masked(ref_im, mid_bad, mid_bm, mdx, mdy, um_per_px, (255, 80, 80)), (255, 120, 120)),
            (f"{ihc_id} raw (320um)", ihc_im, (140, 200, 255)),
            (f"ref+ihc {ihc_ch[0].upper()} {ihc_ang:.1f}d", paste_blend_masked(ref_im, ihc_gt, ihc_gm, idx, idy, um_per_px), (120, 255, 140)),
            ("ctrl bad-flip ihc", paste_blend_masked(ref_im, ihc_bad, ihc_bm, idx, idy, um_per_px, (255, 80, 80)), (255, 120, 120)),
            ("mid+ihc 3D overlap", blend_pair_on_ref((ref_im.height, ref_im.width), mid_gt, mid_gm, mdx, mdy, ihc_gt, ihc_gm, idx, idy, um_per_px), (220, 200, 255)),
        ]
        for c, (label, pim, color) in enumerate(panels):
            canvas.paste(pim.resize((sz, sz), Image.Resampling.LANCZOS), (c * sz, r * sz))
            draw.rectangle([c * sz, r * sz, c * sz + sz - 1, r * sz + 18], fill=(0, 0, 0))
            draw.text((c * sz + 4, r * sz + 3), label, fill=color)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(args.out)
    print(f"Saved {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
