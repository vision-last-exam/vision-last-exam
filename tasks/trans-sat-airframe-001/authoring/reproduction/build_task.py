#!/usr/bin/env python3
"""Portable reproduction script for vle/trans-sat-airframe-001.

Usage:
    python3 build_task.py \
        --rareplanes-dir /path/to/rareplanes \
        --geojson-dir /path/to/rareplanes_geojsons \
        --out-dir /path/to/task_out

Expected layout inside --rareplanes-dir (downloaded from `dronefreak/RarePlanes` on Hugging Face;
either the repository root with `data/` or the `data/` directory itself):
    annotations/train.json, annotations/valid.json, annotations/test.json
    images/train/*.png, images/valid/*.png, images/test/*.png
    (or data/annotations/*.json and data/images/<split>/*.png)

Optional --geojson-dir (from `s3://rareplanes-public/real/tarballs/`, either extracted
`*.geojson` files or the `RarePlanes_*_geojson_aircraft_tiled.tar.gz` archives):
    Reproduces `environment/assets/tile_scales.json` (per-axis ground sample distance in
    meters per pixel, `m_per_px_x` and `m_per_px_y`) from the paired EPSG:4326 GeoJSON polygons.
"""
import argparse
import json
import math
import statistics
import tarfile
from collections import defaultdict
from pathlib import Path
import cv2


def _load_geojsons(geojson_dir: Path, wanted_stems: set[str]) -> dict[str, dict]:
    found: dict[str, dict] = {}
    if not geojson_dir.exists():
        return found
    for p in sorted(geojson_dir.rglob("*.geojson")):
        if p.stem in wanted_stems and p.stem not in found:
            found[p.stem] = json.loads(p.read_text(encoding="utf-8"))
    if len(found) < len(wanted_stems):
        for tgz in sorted(geojson_dir.rglob("*.tar.gz")):
            with tarfile.open(tgz, "r:gz") as tf:
                for member in tf.getmembers():
                    if member.isfile() and member.name.endswith(".geojson"):
                        stem = Path(member.name).stem
                        if stem in wanted_stems and stem not in found:
                            fobj = tf.extractfile(member)
                            if fobj is not None:
                                found[stem] = json.loads(fobj.read().decode("utf-8"))
    return found


def _compute_tile_scale(geojson_doc: dict, coco_anns: list[dict]) -> dict[str, float]:
    """Derive exact per-axis meters/pixel (m_per_px_x, m_per_px_y) for an EPSG:4326 tile."""
    feats = geojson_doc["features"]
    dx_ratios: list[float] = []
    dy_ratios: list[float] = []
    lats: list[float] = []
    for feat in feats:
        props = feat["properties"]
        coords = feat["geometry"]["coordinates"][0]
        lons = [c[0] for c in coords]
        las = [c[1] for c in coords]
        m_w = float(props["wingspan"])
        m_l = float(props["length"])
        best_ann = min(
            coco_anns,
            key=lambda a: abs(float(a["attributes"]["wingspan"]) - m_w)
            + abs(float(a["attributes"]["length"]) - m_l),
        )
        bw, bh = float(best_ann["bbox"][2]), float(best_ann["bbox"][3])
        if bw > 5.0 and bh > 5.0:
            dx_ratios.append((max(lons) - min(lons)) / bw)
            dy_ratios.append((max(las) - min(las)) / bh)
        lats.append(float(coords[0][1]))

    deg_per_px_x = statistics.median(dx_ratios)
    deg_per_px_y = statistics.median(dy_ratios)
    lat_rad = math.radians(sum(lats) / len(lats))
    # Standard WGS84 ellipsoid meridian & parallel arc lengths (meters per degree)
    m_per_deg_lat = (
        111132.92
        - 559.82 * math.cos(2.0 * lat_rad)
        + 1.175 * math.cos(4.0 * lat_rad)
    )
    m_per_deg_lon = (
        111412.84 * math.cos(lat_rad)
        - 93.5 * math.cos(3.0 * lat_rad)
    )
    return {
        "m_per_px_x": round(deg_per_px_x * m_per_deg_lon, 6),
        "m_per_px_y": round(deg_per_px_y * m_per_deg_lat, 6),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rareplanes-dir", required=True, type=Path)
    ap.add_argument("--geojson-dir", type=Path, default=None)
    ap.add_argument(
        "--mapping",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "provenance/source_mapping.json",
    )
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

    wanted_stems = {Path(item["file"]).stem for item in prov["tiles"]}
    geojsons = _load_geojsons(args.geojson_dir, wanted_stems) if args.geojson_dir else {}

    tiles_out = args.out_dir / "environment/assets/tiles"
    tiles_out.mkdir(parents=True, exist_ok=True)
    gt_tiles = {}
    tile_scales = {}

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
        stem = Path(fn).stem
        if stem in geojsons:
            tile_scales[tid] = _compute_tile_scale(geojsons[stem], anns)

    (args.out_dir / "tests").mkdir(parents=True, exist_ok=True)
    (args.out_dir / "tests/gt.json").write_text(
        json.dumps(
            {
                "image_size": [512, 512],
                "smallest_point_margin_px": 15.0,
                "wingspan_ratio_abs_tol": 0.25,
                "wingspan_ratio_rel_tol": 0.15,
                "tiles": gt_tiles,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    if len(tile_scales) == len(prov["tiles"]):
        scales_path = args.out_dir / "environment/assets/tile_scales.json"
        scales_path.write_text(
            json.dumps(
                {
                    "description": (
                        "Per-axis ground sample distance (meters per pixel) for each 512x512 "
                        "EPSG:4326 satellite tile. Compute physical wingtip-to-wingtip wingspan "
                        "in meters as hypot((x2 - x1) * m_per_px_x, (y2 - y1) * m_per_px_y)."
                    ),
                    "tiles": tile_scales,
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
    print(
        f"Reproduced {len(gt_tiles)} tiles into {args.out_dir}"
        + (f" (with tile_scales.json for {len(tile_scales)} tiles)" if tile_scales else "")
    )


if __name__ == "__main__":
    main()
