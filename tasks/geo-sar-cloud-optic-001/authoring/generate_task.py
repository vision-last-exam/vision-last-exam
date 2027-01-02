#!/usr/bin/env python3
"""Reproducible asset and ground-truth generator for geo-sar-cloud-optic-001.

Inputs:
  Co-registered 512x512 Copernicus Sentinel-2 L2A (RGB, partially cloud-obscured)
  and Sentinel-1 RTC C-band SAR (VV backscatter, grayscale) rasters downloaded from
  the Microsoft Planetary Computer STAC API using the exact STAC item IDs and bounding
  boxes recorded in authoring/provenance_and_baselines.json.

Usage:
  1. Exact reproduction from downloaded raw 512x512 Sentinel-1/2 rasters and committed manifests:
     python3 authoring/generate_task.py --raw-dir /path/to/sar_cloud_raw --task-dir . --out-dir /tmp/repro
"""

import argparse
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

PARENT_SIZE = 384
QUERY_SIZE = 128
DEFAULT_NOISE_SEED = 999


def circular_mask(size: int, radius: float | None = None) -> np.ndarray:
    if radius is None:
        radius = size / 2.0 - 1.5
    yy, xx = np.ogrid[:size, :size]
    c = (size - 1) / 2.0
    return ((xx - c) ** 2 + (yy - c) ** 2) <= radius ** 2


def render_optical_parent(s2_512: np.ndarray, mask384: np.ndarray) -> np.ndarray:
    s2_384 = cv2.resize(s2_512, (PARENT_SIZE, PARENT_SIZE), interpolation=cv2.INTER_AREA)
    s2_384[~mask384] = 0
    return s2_384


def render_sar_query(
    s1_512: np.ndarray,
    cx_384: float,
    cy_384: float,
    rot_deg: float,
    scale_384: float,
    rng: np.random.Generator,
) -> np.ndarray:
    clahe = cv2.createCLAHE(clipLimit=2.2, tileGridSize=(8, 8))
    s1_enh = clahe.apply(s1_512).astype(np.float32)
    src_f = cv2.GaussianBlur(s1_enh, (0, 0), sigmaX=2.1, sigmaY=2.1)
    ratio = 512.0 / float(PARENT_SIZE)
    cx_512 = (cx_384 + 0.5) * ratio - 0.5
    cy_512 = (cy_384 + 0.5) * ratio - 0.5
    scale_256 = (scale_384 / ratio) * 2.0
    m_aff = cv2.getRotationMatrix2D((cx_512, cy_512), rot_deg, scale_256)
    m_aff[0, 2] += 127.5 - cx_512
    m_aff[1, 2] += 127.5 - cy_512
    q256 = cv2.warpAffine(src_f, m_aff, (256, 256), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
    q = cv2.resize(q256, (QUERY_SIZE, QUERY_SIZE), interpolation=cv2.INTER_AREA)
    blur = cv2.GaussianBlur(q, (0, 0), sigmaX=1.0)
    q = q + 0.35 * (q - blur)
    q = q + rng.normal(0.0, 2.0, size=q.shape).astype(np.float32)
    mask128 = circular_mask(QUERY_SIZE, 62.5)
    vals = q[mask128]
    p2, p98 = np.percentile(vals, [2, 98])
    if p98 - p2 < 10.0:
        p98 = p2 + 10.0
    q_norm = np.clip((q - p2) / (p98 - p2) * 255.0, 0, 255).astype(np.uint8)
    q_norm[~mask128] = 0
    return q_norm


def find_raw_pair(raw_dir: Path, site_name: str) -> tuple[Path, Path]:
    s1_matches = sorted(raw_dir.glob(f"*_{site_name}_s1.png"))
    s2_matches = sorted(raw_dir.glob(f"*_{site_name}_s2.png"))
    if not s1_matches or not s2_matches:
        raise FileNotFoundError(f"Raw pair not found for {site_name} in {raw_dir}")
    return s1_matches[0], s2_matches[0]


def reproduce_from_manifests(raw_dir: Path, task_dir: Path, out_dir: Path, seed: int) -> None:
    gt = json.loads((task_dir / "tests/gt.json").read_text(encoding="utf-8"))
    ref_ann = json.loads(
        (task_dir / "environment/assets/references/reference_annotations.json").read_text(encoding="utf-8")
    )["references"]
    prov = json.loads((task_dir / "authoring/provenance_and_baselines.json").read_text(encoding="utf-8"))
    ref_sites = [s["site"] for s in prov["sites"] if s["role"].startswith("ref_")]

    for sub in ("environment/assets/references", "environment/assets/optical", "environment/assets/sar", "tests"):
        (out_dir / sub).mkdir(parents=True, exist_ok=True)

    mask384 = circular_mask(PARENT_SIZE, 190.5)
    rng = np.random.default_rng(seed)

    for qfn, entry in sorted(gt["matches"].items()):
        s1_p, s2_p = find_raw_pair(raw_dir, entry["site"])
        s1_512 = np.array(Image.open(s1_p).convert("L"))
        s2_512 = np.array(Image.open(s2_p).convert("RGB"))
        par = render_optical_parent(s2_512, mask384)
        qry = render_sar_query(s1_512, entry["center_x"], entry["center_y"], entry["rotation_deg"], entry["scale"], rng)
        Image.fromarray(par).save(out_dir / "environment/assets/optical" / entry["parent"], optimize=True)
        Image.fromarray(qry).save(out_dir / "environment/assets/sar" / qfn, optimize=True)

    for (qfn, rinfo), rsite in zip(sorted(ref_ann.items()), ref_sites):
        s1_p, s2_p = find_raw_pair(raw_dir, rsite)
        s1_512 = np.array(Image.open(s1_p).convert("L"))
        s2_512 = np.array(Image.open(s2_p).convert("RGB"))
        par = render_optical_parent(s2_512, mask384)
        qry = render_sar_query(s1_512, rinfo["center_x"], rinfo["center_y"], rinfo["rotation_deg"], rinfo["scale"], rng)
        Image.fromarray(par).save(out_dir / "environment/assets/references" / rinfo["parent"], optimize=True)
        Image.fromarray(qry).save(out_dir / "environment/assets/references" / qfn, optimize=True)

    (out_dir / "environment/assets/references/reference_annotations.json").write_text(
        json.dumps({"references": ref_ann}, indent=2) + "\n", encoding="utf-8"
    )
    (out_dir / "tests/gt.json").write_text(json.dumps(gt, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Regenerate geo-sar-cloud-optic-001 assets and gt.json.")
    parser.add_argument("--raw-dir", type=Path, required=True, help="Directory with raw 512x512 Sentinel-1/2 PNGs")
    parser.add_argument("--task-dir", type=Path, required=True, help="Existing task directory with manifests")
    parser.add_argument("--out-dir", type=Path, required=True, help="Output directory")
    parser.add_argument("--seed", type=int, default=DEFAULT_NOISE_SEED, help="RNG seed for isotropic noise floor")
    args = parser.parse_args()
    reproduce_from_manifests(args.raw_dir, args.task_dir, args.out_dir, args.seed)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
