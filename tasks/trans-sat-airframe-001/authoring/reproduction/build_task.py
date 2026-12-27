#!/usr/bin/env python3
"""Portable reproduction script for vle/trans-sat-airframe-001.

Usage:
    python3 build_task.py --rareplanes-dir /path/to/rareplanes --out-dir /path/to/task_out

Expected layout inside --rareplanes-dir (downloaded from `dronefreak/RarePlanes` on Hugging Face;
either the repository root with `data/` or the `data/` directory itself):
    annotations/train.json, annotations/valid.json, annotations/test.json
    images/train/*.png, images/valid/*.png, images/test/*.png
    (or data/annotations/*.json and data/images/<split>/*.png)
"""
import argparse
import json
from collections import defaultdict
from pathlib import Path
import cv2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rareplanes-dir", required=True, type=Path)
    ap.add_argument("--mapping", type=Path, default=Path(__file__).resolve().parents[1] / "provenance/source_mapping.json")
    ap.add_argument("--out-dir", required=True, type=Path)
    args = ap.parse_args()

    prov = json.loads(args.mapping.read_text(encoding="utf-8"))
    ann_index = {}
    for split in ("train", "valid", "test"):
        ann_file = args.rareplanes_dir / "annotations" / f"{split}.json"
        if not ann_file.exists():
            ann_file = args.rareplanes_dir / "data" / "annotations" / f"{split}.json"
        if not ann_file.exists():
            ann_file = args.rareplanes_dir / f"{split}.json"
        if not ann_file.exists():
            continue
        data = json.loads(ann_file.read_text(encoding="utf-8"))
        by_img = defaultdict(list)
        for a in data["annotations"]:
            by_img[a["image_id"]].append(a)
        for im in data["images"]:
            ann_index[(split, im["file_name"])] = by_img[im["id"]]

    tiles_out = args.out_dir / "environment/assets/tiles"
    tiles_out.mkdir(parents=True, exist_ok=True)
    gt_tiles = {}

    for item in prov["tiles"]:
        tid = item["tile"]
        split = item["split"]
        fn = item["file"]
        src_img = args.rareplanes_dir / "images" / split / fn
        if not src_img.exists():
            src_img = args.rareplanes_dir / "data" / "images" / split / fn
        if not src_img.exists():
            src_img = args.rareplanes_dir / "curated_pool" / fn
        im = cv2.imread(str(src_img))
        if im is None or im.shape[:2] != (512, 512):
            raise RuntimeError(f"Missing or invalid 512x512 tile: {src_img}")
        cv2.imwrite(str(tiles_out / f"{tid}.png"), im, [cv2.IMWRITE_PNG_COMPRESSION, 9])

        anns = ann_index[(split, fn)]
        ws_vals = [float(a["attributes"]["wingspan"]) for a in anns]
        min_ws, max_ws = min(ws_vals), max(ws_vals)
        min_tol_m = max(1.5, 0.12 * min_ws)
        smallest_boxes = [
            [round(float(v), 2) for v in a["bbox"]]
            for a in anns
            if float(a["attributes"]["wingspan"]) <= min_ws + min_tol_m
        ]
        gt_tiles[tid] = {
            "aircraft_count": len(anns),
            "swept_wing_count": sum(1 for a in anns if a["attributes"]["wing_type"] == "swept"),
            "has_four_engine": any(int(a["attributes"].get("num_engines", 0)) == 4 for a in anns),
            "smallest_aircraft_boxes": smallest_boxes,
            "wingspan_ratio": round(max_ws / min_ws, 4),
            "min_wingspan_m": round(min_ws, 2),
            "max_wingspan_m": round(max_ws, 2),
        }

    (args.out_dir / "tests").mkdir(parents=True, exist_ok=True)
    (args.out_dir / "tests/gt.json").write_text(json.dumps({
        "image_size": [512, 512],
        "smallest_point_margin_px": 15.0,
        "wingspan_ratio_abs_tol": 0.25,
        "wingspan_ratio_rel_tol": 0.15,
        "tiles": gt_tiles,
    }, indent=2) + "\n", encoding="utf-8")
    print(f"Reproduced {len(gt_tiles)} tiles into {args.out_dir}")


if __name__ == "__main__":
    main()
