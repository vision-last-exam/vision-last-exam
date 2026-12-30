#!/usr/bin/env python3
"""Read-only offline visual verification sheet renderer for med-histology-serial-001.

Reads only environment/assets/ and tests/gt.json and renders a 5-row comparison:
  Col 1: Reference HES field (hes_01..hes_05)
  Col 2: Raw target IHC field (matched ihc_XX)
  Col 3: Canonicalized IHC (Step 1 mirror if flipped -> Step 2 PIL.Image.rotate(ccw_deg))
  Col 4: 50/50 GT overlay (HES + canonicalized IHC)
  Col 5: Wrong-chirality control overlay (opposite flip, same ccw_deg)
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

TASK_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = TASK_DIR / "environment" / "assets"
GT_PATH = TASK_DIR / "tests" / "gt.json"


def align_ihc(img: Image.Image, chirality: str, ccw_deg: float) -> Image.Image:
    step1 = ImageOps.mirror(img) if chirality == "flipped" else img.copy()
    return step1.rotate(ccw_deg, resample=Image.Resampling.BICUBIC, fillcolor=(245, 245, 245))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=Path("/tmp/med_histology_serial_001_overlay_check.png"))
    args = ap.parse_args()

    gt = json.loads(GT_PATH.read_text(encoding="utf-8"))
    hes_ids: list[str] = list(gt["hes_ids"])
    gt_map: dict[str, dict[str, object]] = gt["ground_truth"]

    tile = 240
    pad = 10
    header = 24
    sheet = Image.new("RGB", (5 * (tile + pad) + pad, len(hes_ids) * (tile + header + pad) + pad), (18, 18, 18))
    draw = ImageDraw.Draw(sheet)

    for row, hid in enumerate(hes_ids):
        entry = gt_map[hid]
        iid = str(entry["ihc_id"])
        chir = str(entry["chirality"])
        ang = float(str(entry["ccw_deg"]))
        wrong_chir = "unflipped" if chir == "flipped" else "flipped"

        hes_im = Image.open(ASSETS_DIR / "hes" / f"{hid}.png").convert("RGB")
        ihc_im = Image.open(ASSETS_DIR / "ihc" / f"{iid}.png").convert("RGB")
        canon = align_ihc(ihc_im, chir, ang)
        wrong = align_ihc(ihc_im, wrong_chir, ang)
        gt_blend = Image.blend(hes_im, canon, alpha=0.5)
        wrong_blend = Image.blend(hes_im, wrong, alpha=0.5)

        cols = [
            (hes_im, f"{hid} (HES ref)", (255, 230, 120)),
            (ihc_im, f"{iid} (IHC raw)", (140, 220, 255)),
            (canon, f"GT: {chir}, {ang:.1f}d", (140, 255, 160)),
            (gt_blend, "50/50 GT Overlay", (255, 180, 225)),
            (wrong_blend, f"Control ({wrong_chir})", (255, 130, 130)),
        ]
        y0 = pad + row * (tile + header + pad)
        for c_idx, (im_c, title, color) in enumerate(cols):
            x0 = pad + c_idx * (tile + pad)
            draw.text((x0 + 2, y0 + 3), title, fill=color)
            sheet.paste(im_c.resize((tile, tile), Image.Resampling.LANCZOS), (x0, y0 + header))

    args.out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(args.out)
    print(f"Wrote verification sheet to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
