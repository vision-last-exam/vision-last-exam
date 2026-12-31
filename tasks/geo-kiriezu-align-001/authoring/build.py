#!/usr/bin/env python3
"""Build geo-kiriezu-align-001 assets from cached CODH/NDL Kiriezu crops and Overpass OSM JSON.

Inputs (--raw-dir):
  sheets_index.json, crops_info.json, ndl_<sid>.json, kcrop_<sid>.jpg, osm_<sid>.json

Outputs (--task-root):
  environment/assets/kiriezu_01..10.png   (512x512 grayscale, text/crest erased, metadata stripped)
  environment/assets/modern_A..J.png      (512x512 grayscale, randomly rotated, label-free OSM)
  tests/gt.json                           (10-entry 1-to-1 bijection ground truth)
  authoring/provenance_manifest.json      (SHA-256, exact bboxes, rotations, residuals, seed)
  authoring/gt_proof.jpg                  (side-by-side contact sheet for visual verification)
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import random
import re
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

SEED = 2026123123

# 10 strictly non-overlapping Edo neighborhoods (pairwise center distance >= 1.59 km, 0 bbox overlap)
# Selected purely on objective criteria: non-overlap, >=50 CODH markers, rich street/canal topology.
SELECTED_SHEETS = [
    ("02", "Tsukiji / Hatchobori"),
    ("03", "Nihonbashi / Kanda / Hamacho"),
    ("04", "Shiba / Atago"),
    ("06", "Surugadai / Ogawamachi"),
    ("08", "Yotsuya"),
    ("12", "Ichigaya / Ushigome"),
    ("13", "Shitaya / Ueno"),
    ("14", "Fukagawa"),
    ("16", "Honjo"),
    ("20", "Hongo / Yushima"),
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def save_clean_gray_png(arr: np.ndarray, out_path: Path) -> None:
    """Save 512x512 8-bit grayscale PNG with zero metadata/text chunks."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    im = Image.fromarray(arr.astype(np.uint8), mode="L")
    im.save(out_path, format="PNG", optimize=True)


def normalize_tone(arr: np.ndarray, target_mean: float = 198.0, target_std: float = 36.0) -> np.ndarray:
    x = arr.astype(np.float32)
    m, sd = float(np.mean(x)), float(np.std(x)) + 1e-6
    x = (x - m) / sd * target_std + target_mean
    return np.clip(x, 18.0, 250.0).astype(np.uint8)


def erase_kiriezu_text(img_bgr: np.ndarray, ndl_json: dict, crop_meta: dict) -> tuple[np.ndarray, dict]:
    """Erase all kanji place names, samurai house labels, and family crests while preserving topology."""
    rx, ry, side = crop_meta["rx"], crop_meta["ry"], crop_meta["side"]
    sc = 1024.0 / side
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    hsv = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV)
    H, S, V = hsv[:, :, 0], hsv[:, :, 1], hsv[:, :, 2]

    # Woodblock water (blue-teal canals, moats, rivers, ponds)
    water = ((H >= 82) & (H <= 130) & (S >= 42) & (V >= 45) & (V <= 215)).astype(np.uint8)
    water = cv2.morphologyEx(water, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    water = cv2.morphologyEx(water, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))

    # Compact red/vermilion/ochre crests and circular stamps (up to ~125px diameter)
    red = (((H < 12) | (H > 166)) & (S > 90) & (V < 220)).astype(np.uint8)
    nr, lr, sr, _ = cv2.connectedComponentsWithStats(red, connectivity=8)
    crest = np.zeros_like(red)
    n_crests = 0
    for k in range(1, nr):
        area = sr[k, cv2.CC_STAT_AREA]
        bw, bh = sr[k, cv2.CC_STAT_WIDTH], sr[k, cv2.CC_STAT_HEIGHT]
        if 40 <= area < 6000 and max(bw, bh) < 125:
            bbox_fill = area / max(1, bw * bh)
            if area < 1800 or (0.35 <= bbox_fill <= 0.92 and 0.65 <= bw / max(1, bh) <= 1.55):
                crest[lr == k] = 1
                n_crests += 1

    # Also detect circular orange/vermilion/brown family or compass seals (e.g., hollow or filled rings)
    sat_blob = ((S > 75) & (V < 205) & (water == 0)).astype(np.uint8)
    sat_blob = cv2.morphologyEx(sat_blob, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
    contours, _ = cv2.findContours(sat_blob, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    for cnt in contours:
        x, y, bw, bh = cv2.boundingRect(cnt)
        if 40 <= max(bw, bh) <= 145:
            ar = bw / max(1, bh)
            (cx_, cy_), rad = cv2.minEnclosingCircle(cnt)
            c_area = cv2.contourArea(cnt)
            circ_fill = c_area / max(1.0, math.pi * rad * rad)
            if 0.78 <= ar <= 1.28 and circ_fill >= 0.62:
                cv2.drawContours(crest, [cnt], -1, 1, thickness=-1)
                n_crests += 1

    # Local paper background closing for dark ink detection (25x25 catches bold temple kanji)
    bg = cv2.morphologyEx(gray, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (25, 25)))
    diff = bg.astype(np.int16) - gray.astype(np.int16)
    ink_all = ((diff > 10) & (water == 0)).astype(np.uint8)

    # Also mask dark ink inside all CODH/NDL annotated text bounding boxes (even over bridges/water)
    ndl_box = np.zeros((1024, 1024), dtype=np.uint8)
    n_ndl_boxes = 0
    for m in ndl_json["selections"][0]["members"]:
        mm = re.search(r"#xywh=(\d+),(\d+),(\d+),(\d+)", m["@id"])
        if not mm:
            continue
        x, y, w, h = map(int, mm.groups())
        x1 = max(0, int((x - rx) * sc) - 3)
        y1 = max(0, int((y - ry) * sc) - 3)
        x2 = min(1024, int((x + w - rx) * sc) + 3)
        y2 = min(1024, int((y + h - ry) * sc) + 3)
        if x2 > x1 and y2 > y1:
            ndl_box[y1:y2, x1:x2] = 1
            n_ndl_boxes += 1
    ink_ndl = ((diff > 9) & (ndl_box > 0)).astype(np.uint8)

    # Also catch circular/emblem dark stamps (e.g., S12 round estate emblem) inside non-water regions
    crest_dil = cv2.dilate(crest, np.ones((7, 7), np.uint8), iterations=1)
    # Catch any isolated near-circular dark blob (radius 10..48px) not touching water
    dark_blob = ((gray < 105) & (water == 0)).astype(np.uint8)
    ndb, ldb, sdb, _ = cv2.connectedComponentsWithStats(dark_blob, connectivity=8)
    for k in range(1, ndb):
        area = sdb[k, cv2.CC_STAT_AREA]
        bw, bh = sdb[k, cv2.CC_STAT_WIDTH], sdb[k, cv2.CC_STAT_HEIGHT]
        if 300 <= area <= 8500 and max(bw, bh) < 120:
            ar = bw / max(1, bh)
            fill = area / max(1, bw * bh)
            if 0.72 <= ar <= 1.38 and fill >= 0.55:
                crest_dil[ldb == k] = 1

    erase = cv2.dilate((ink_all | ink_ndl | crest_dil).astype(np.uint8), np.ones((3, 3), np.uint8), iterations=1)
    inp = cv2.inpaint(gray, (erase * 255).astype(np.uint8), 3, cv2.INPAINT_TELEA)

    # Restore ONLY long straight structural lines (len >= 37px, high contrast, outside ndl_box & water)
    # so street/block outlines remain crisp while compact kanji stacks stay completely erased.
    struct = np.zeros((1024, 1024), dtype=np.uint8)
    ink_hi = (diff > 28).astype(np.uint8)
    for ang in range(0, 180, 15):
        M = cv2.getRotationMatrix2D((19, 19), ang, 1.0)
        k = np.zeros((39, 39), np.uint8)
        cv2.line(k, (0, 19), (38, 19), 1, 1)
        kr = (cv2.warpAffine(k, M, (39, 39)) > 0).astype(np.uint8)
        if kr.sum() >= 28:
            struct |= cv2.morphologyEx(ink_hi, cv2.MORPH_OPEN, kr)
    struct = (struct > 0) & (ndl_box == 0) & (water == 0) & (crest_dil == 0)

    out = cv2.medianBlur(inp, 3).astype(np.float32)
    out[struct] = np.minimum(out[struct], gray[struct].astype(np.float32) * 0.80 + 30.0)
    # Gentle continuous Lab b* emphasis: Kiriezu streets are printed in warm yellow ink
    # (+25..40 b* above cream blocks). Mapping excess b* subtly upward gives pale road ribbons
    # clean woodblock readability on low-contrast sheets (S06/S12/S08) with zero thresholding.
    lab_b = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2LAB)[:, :, 2].astype(np.float32)
    b_med = float(np.median(lab_b))
    b_excess = np.clip(lab_b - (b_med + 9.0), 0.0, 42.0) * (1.0 - water.astype(np.float32)) * (1.0 - crest_dil.astype(np.float32))
    # Shade non-road paper slightly downward relative to yellow streets so street ribbons read clearly
    out = out - 0.0
    road_soft = cv2.GaussianBlur(b_excess / 42.0, (3, 3), 0.7)
    out = out * (1.0 - 0.42 * road_soft) + 244.0 * (0.42 * road_soft)
    # Subtle soft shading of dark blue water bodies in neutral grayscale
    out = np.where(water > 0, np.clip(gray.astype(np.float32) * 0.78, 45.0, 138.0), out)
    out_512 = cv2.resize(out, (512, 512), interpolation=cv2.INTER_AREA)
    out_norm = normalize_tone(out_512, target_mean=198.0, target_std=36.0)
    stats = {
        "ndl_boxes_in_crop": n_ndl_boxes,
        "red_crests_erased": n_crests,
        "erased_pixel_frac": round(float(np.mean(erase > 0)), 4),
        "water_pixel_frac": round(float(np.mean(water > 0)), 4),
    }
    return out_norm, stats


def render_modern_osm(
    osm_data: dict,
    clat: float,
    clon: float,
    ground_km: float,
    rot_deg: float,
    out_size: int = 512,
    rng: np.random.Generator | None = None,
) -> np.ndarray:
    """Render pure vector OSM roads + waterways in clean monochrome (zero text, labels, icons, borders)."""
    render_sz = 1024
    span_m = ground_km * 1000.0 * 1.55
    px_per_m = render_sz / span_m
    cos_lat = math.cos(math.radians(clat))

    def to_px(lat: float, lon: float) -> list[int]:
        x = (lon - clon) * 111320.0 * cos_lat * px_per_m + render_sz / 2.0
        y = -(lat - clat) * 110940.0 * px_per_m + render_sz / 2.0
        return [int(round(x)), int(round(y))]

    canvas = np.full((render_sz, render_sz), 232, dtype=np.uint8)
    water_polys = []
    water_lines = []
    roads_by_tier: dict[int, list[np.ndarray]] = {0: [], 1: [], 2: [], 3: []}
    hw_tier = {
        "motorway": 3, "trunk": 3, "primary": 3,
        "secondary": 2, "tertiary": 2,
        "primary_link": 2, "secondary_link": 2, "trunk_link": 2, "motorway_link": 2, "tertiary_link": 1,
        "unclassified": 1, "residential": 1, "living_street": 0,
    }
    for el in osm_data.get("elements", []):
        tags = el.get("tags", {})
        if el["type"] == "way" and "geometry" in el:
            pts = np.array([to_px(g["lat"], g["lon"]) for g in el["geometry"]], dtype=np.int32)
            if len(pts) < 2:
                continue
            if tags.get("natural") == "water" or tags.get("landuse") == "basin":
                if np.all(pts[0] == pts[-1]) and len(pts) >= 4:
                    water_polys.append(pts)
                else:
                    water_lines.append((pts, 8))
            elif "waterway" in tags:
                ww = tags["waterway"]
                th = 18 if ww == "river" else (11 if ww == "canal" else 5)
                water_lines.append((pts, th))
            elif "highway" in tags:
                t = hw_tier.get(tags["highway"], 0)
                roads_by_tier[t].append(pts)
        elif el["type"] == "relation" and tags.get("natural") == "water" and "members" in el:
            for mem in el["members"]:
                if mem.get("role") == "outer" and "geometry" in mem:
                    pts = np.array([to_px(g["lat"], g["lon"]) for g in mem["geometry"]], dtype=np.int32)
                    if len(pts) >= 3:
                        water_polys.append(pts)

    for poly in water_polys:
        cv2.fillPoly(canvas, [poly], 112)
    for pts, th in water_lines:
        cv2.polylines(canvas, [pts], False, 112, thickness=th, lineType=cv2.LINE_AA)

    widths = {0: 2, 1: 3, 2: 5, 3: 7}
    for t in (0, 1, 2, 3):
        for pts in roads_by_tier[t]:
            cv2.polylines(canvas, [pts], False, 86, thickness=widths[t] + 2, lineType=cv2.LINE_AA)
    for t in (0, 1, 2, 3):
        for pts in roads_by_tier[t]:
            cv2.polylines(canvas, [pts], False, 248, thickness=widths[t], lineType=cv2.LINE_AA)

    M = cv2.getRotationMatrix2D((render_sz / 2.0, render_sz / 2.0), rot_deg, 1.0)
    canvas = cv2.warpAffine(canvas, M, (render_sz, render_sz), flags=cv2.INTER_LINEAR, borderValue=232)
    half_crop = int(round(render_sz / (1.55 * 2.0)))
    cx = render_sz // 2
    crop = canvas[cx - half_crop : cx + half_crop, cx - half_crop : cx + half_crop]
    out = cv2.resize(crop, (out_size, out_size), interpolation=cv2.INTER_AREA)
    # Very gentle paper grain so global histogram/std isn't an artificial flat-spike vs woodblock
    if rng is not None:
        noise = rng.normal(0.0, 2.2, size=out.shape).astype(np.float32)
        out = np.clip(out.astype(np.float32) + noise, 0.0, 255.0).astype(np.uint8)
    return normalize_tone(out, target_mean=198.0, target_std=36.0)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw-dir", required=True)
    ap.add_argument("--task-root", required=True)
    args = ap.parse_args()

    raw_dir = Path(args.raw_dir)
    task_root = Path(args.task_root)
    assets_dir = task_root / "environment" / "assets"
    tests_dir = task_root / "tests"
    auth_dir = task_root / "authoring"
    assets_dir.mkdir(parents=True, exist_ok=True)
    tests_dir.mkdir(parents=True, exist_ok=True)
    auth_dir.mkdir(parents=True, exist_ok=True)

    py_rng = random.Random(SEED)
    np_rng = np.random.default_rng(SEED)

    sheets_idx = {x["sheet"]: x for x in json.loads((raw_dir / "sheets_index.json").read_text(encoding="utf-8"))}
    crops_info = json.loads((raw_dir / "crops_info.json").read_text(encoding="utf-8"))

    # Random permutation of modern labels A..J and random ordering of Kiriezu sheets 01..10
    sheet_order = list(SELECTED_SHEETS)
    py_rng.shuffle(sheet_order)
    modern_letters = list("ABCDEFGHIJ")
    py_rng.shuffle(modern_letters)

    gt_map: dict[str, str] = {}
    items_manifest = []

    proof_pairs = []

    for i, ((sid, district_name), mod_letter) in enumerate(zip(sheet_order, modern_letters), start=1):
        k_id = f"kiriezu_{i:02d}"
        m_id = f"modern_{mod_letter}"
        c = crops_info[sid]
        smeta = sheets_idx[sid]
        ndl_json = json.loads((raw_dir / f"ndl_{sid}.json").read_text(encoding="utf-8"))
        k_bgr = cv2.imread(str(raw_dir / f"kcrop_{sid}.jpg"))
        if k_bgr is None:
            raise FileNotFoundError(f"Missing kcrop_{sid}.jpg")

        # 1. Clean 1850s Kiriezu crop (preserve original woodblock orientation!)
        k_img, k_stats = erase_kiriezu_text(k_bgr, ndl_json, c)
        k_path = assets_dir / f"{k_id}.png"
        save_clean_gray_png(k_img, k_path)

        # 2. Compute affine rotation angle of Kiriezu relative to east/north (for QA proof only!)
        A = np.array([[c["coef"][0][0], c["coef"][1][0]], [c["coef"][0][1], c["coef"][1][1]]])
        e_k = np.linalg.inv(A) @ np.array([1.0, 0.0])
        aligned_rot_deg = -math.degrees(math.atan2(e_k[1], e_k[0]))
        # 3. Assign random continuous azimuth rotation for the delivered modern map!
        rand_rot_deg = round(py_rng.uniform(0.0, 360.0), 2)

        osm_data = json.loads((raw_dir / f"osm_{sid}.json").read_text(encoding="utf-8"))
        m_img = render_modern_osm(osm_data, c["clat"], c["clon"], c["ground_km"], rand_rot_deg, 512, np_rng)
        m_path = assets_dir / f"{m_id}.png"
        save_clean_gray_png(m_img, m_path)

        m_aligned = render_modern_osm(osm_data, c["clat"], c["clon"], c["ground_km"], aligned_rot_deg, 512, None)
        proof_pairs.append((k_id, m_id, sid, district_name, rand_rot_deg, aligned_rot_deg, k_img, m_aligned, m_img))

        gt_map[k_id] = m_id
        # Sort of extra diagnostic metadata
        items_manifest.append({
            "kiriezu_id": k_id,
            "modern_id": m_id,
            "sheet": sid,
            "year": smeta["year"],
            "district": district_name,
            "description_ja": smeta["desc"],
            "iiif_service": smeta["iiif_service"],
            "curation_url": smeta["curation_url"],
            "crop_px": [c["rx"], c["ry"], c["side"], c["side"]],
            "center_lat_lon": [round(c["clat"], 6), round(c["clon"], 6)],
            "bbox_lat_lon": [round(v, 6) for v in c["bbox"]],
            "ground_span_km": round(c["ground_km"], 3),
            "markers_in_crop": c["markers_in_crop"],
            "modern_random_rot_deg": rand_rot_deg,
            "kiriezu_align_rot_deg": round(aligned_rot_deg, 2),
            "kiriezu_sha256": sha256_file(k_path),
            "modern_sha256": sha256_file(m_path),
            "kiriezu_mean_std": [round(float(k_img.mean()), 2), round(float(k_img.std()), 2)],
            "modern_mean_std": [round(float(m_img.mean()), 2), round(float(m_img.std()), 2)],
            "erasure_stats": k_stats,
        })

    # Verify strict non-overlap and minimum center distance
    def dkm(a, b):
        return math.hypot(
            (a["center_lat_lon"][0] - b["center_lat_lon"][0]) * 110.94,
            (a["center_lat_lon"][1] - b["center_lat_lon"][1]) * 111.32 * math.cos(math.radians(35.69)),
        )

    min_dist = min(
        dkm(items_manifest[i], items_manifest[j])
        for i in range(len(items_manifest))
        for j in range(i + 1, len(items_manifest))
    )
    overlaps = []
    for i in range(len(items_manifest)):
        for j in range(i + 1, len(items_manifest)):
            la1, lo1, la2, lo2 = items_manifest[i]["bbox_lat_lon"]
            lb1, lob1, lb2, lob2 = items_manifest[j]["bbox_lat_lon"]
            if not (la2 < lb1 or lb2 < la1 or lo2 < lob1 or lob2 < lo1):
                overlaps.append((items_manifest[i]["sheet"], items_manifest[j]["sheet"]))

    # Write GT sorted by kiriezu_01..10
    gt_sorted = dict(sorted(gt_map.items()))
    (tests_dir / "gt.json").write_text(json.dumps(gt_sorted, indent=2) + "\n", encoding="utf-8", newline="\n")

    # Write provenance manifest
    manifest = {
        "task_id": "geo-kiriezu-align-001",
        "seed": SEED,
        "sources": [
            {
                "name": "CODH Edo Maps Dataset (Owariya Kiriezu, 1849-1854)",
                "provider": "Center for Open Data in the Humanities (ROIS-DS) / National Diet Library Digital Collections",
                "url": "https://codh.rois.ac.jp/edo-maps/",
                "license": "CC-BY-4.0",
            },
            {
                "name": "OpenStreetMap Road & Waterway Vectors via Overpass API",
                "provider": "OpenStreetMap Contributors",
                "url": "https://www.openstreetmap.org/copyright",
                "license": "ODbL-1.0",
            },
        ],
        "asset_spec": {
            "count": 20,
            "resolution": "512x512",
            "mode": "L (8-bit grayscale PNG, metadata stripped)",
            "total_bytes": sum(p.stat().st_size for p in assets_dir.glob("*.png")),
        },
        "spatial_separation": {
            "min_center_distance_km": round(min_dist, 3),
            "bbox_overlaps": overlaps,
        },
        "items": sorted(items_manifest, key=lambda x: x["kiriezu_id"]),
    }
    (auth_dir / "provenance_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
    )

    # Build gt_proof.jpg: 5 rows x 6 cols (2 pairs per row: Kiriezu | OSM aligned | OSM delivered)
    proof_pairs.sort(key=lambda x: x[0])
    tw = 280
    proof = Image.new("RGB", (tw * 6, tw * 5), (255, 255, 255))
    dr = ImageDraw.Draw(proof)
    for idx_p, (k_id, m_id, sid, dname, r_del, r_al, k_img, m_al, m_del) in enumerate(proof_pairs):
        r = idx_p // 2
        col = (idx_p % 2) * 3
        for offset, (arr, label, color) in enumerate([
            (k_img, f"{k_id} (S{sid} {dname[:14]})", (180, 0, 0)),
            (m_al, f"GT aligned ({r_al:+.0f}d)", (0, 120, 0)),
            (m_del, f"{m_id} (deliv {r_del:.0f}d)", (0, 0, 180)),
        ]):
            tile = Image.fromarray(arr).resize((tw - 4, tw - 4), Image.LANCZOS).convert("RGB")
            proof.paste(tile, ((col + offset) * tw + 2, r * tw + 2))
            dr.rectangle([(col + offset) * tw + 2, r * tw + 2, (col + offset) * tw + tw - 2, r * tw + 18], fill=(255, 255, 255))
            dr.text(((col + offset) * tw + 6, r * tw + 4), label, fill=color)
    proof_path = auth_dir / "gt_proof.jpg"
    proof.save(proof_path, quality=90)

    print(f"BUILT {len(gt_sorted)} pairs, min_dist={min_dist:.2f} km, overlaps={overlaps}")
    print(f"Total PNG asset size: {manifest['asset_spec']['total_bytes'] / (1024*1024):.2f} MiB")
    print(f"GT: {json.dumps(gt_sorted)}")
    print(f"Proof: {proof_path}")


if __name__ == "__main__":
    main()
