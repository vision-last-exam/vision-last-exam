#!/usr/bin/env python3
"""Build forensics-prnu-sensor-001 assets and tests/gt.json from native VISION sensor patches.

Requires pre-downloaded native-orientation (IMREAD_IGNORE_ORIENTATION) 768x768 center crops
from the CC-BY-SA-4.0 VISION Dataset (D05, D14, D18, D29).
"""

from __future__ import annotations

import json
import math
import shutil
from pathlib import Path

import cv2
import numpy as np

TASK_DIR = Path(__file__).resolve().parents[1]
RAW_ROOT = Path(
    "/Users/niky/.gemini/antigravity/brain/c5e826e6-7b02-4d0f-98c3-5e892a20dad7/scratch/raw_data/vision_prnu768"
)

H_SENSOR = 640
W_SENSOR = 640
QSZ = 384
CROP_OFFSET = 64  # center 640x640 window inside 768x768 native patch

CAM_MAP = {
    "CAM_01": "D14_Apple_iPhone5c",
    "CAM_02": "D29_Apple_iPhone5",
    "CAM_03": "D05_Apple_iPhone5c",
    "CAM_04": "D18_Apple_iPhone5c",
}

# 12 visually verified strict_zero_face real natural scenes (3 per camera, non-periodic order).
# Every item has |tilt| >= 1.35 deg and |scale - 1.0| >= 0.036 so both unscaled and untilted
# PRNU shortcuts fail completely, while all 4 evidence corners lie strictly inside [0, 640)^2.
EVIDENCE_SPECS = [
    # (eid, cam_id, nat_suffix, cx, cy, scale, angle_deg, mirrored)
    ("E01", "CAM_03", "0001", 296.5, 344.0, 1.074, 92.65, True),
    ("E02", "CAM_01", "0007", 341.0, 287.5, 0.938, 177.30, False),
    ("E03", "CAM_04", "0001", 282.0, 311.5, 1.116, 272.85, True),
    ("E04", "CAM_02", "0001", 354.5, 336.0, 0.954, 357.60, False),
    ("E05", "CAM_04", "0007", 314.0, 279.0, 1.058, 1.95, True),
    ("E06", "CAM_02", "0002", 289.5, 351.5, 1.092, 182.40, True),
    ("E07", "CAM_01", "0009", 332.0, 304.5, 0.924, 87.55, False),
    ("E08", "CAM_03", "0004", 274.5, 329.0, 1.124, 267.15, False),
    ("E09", "CAM_02", "0010", 346.0, 293.0, 0.962, 91.80, True),
    ("E10", "CAM_04", "0010", 301.5, 362.5, 1.083, 178.10, False),
    ("E11", "CAM_03", "0006", 327.5, 284.0, 0.946, 358.25, True),
    ("E12", "CAM_01", "0010", 291.0, 318.5, 1.105, 271.70, False),
]


def forward_evidence(
    sensor_640: np.ndarray,
    cx: float,
    cy: float,
    scale: float,
    angle_deg: float,
    mirrored: bool,
) -> np.ndarray:
    c_q = (QSZ - 1) / 2.0
    rad = math.radians(angle_deg)
    co, si = math.cos(rad), math.sin(rad)

    # Verify all 4 corners of Q map strictly inside [6, 633]^2 of the 640x640 sensor window
    for u in (0.0, float(QSZ - 1)):
        for v in (0.0, float(QSZ - 1)):
            du = (u - c_q) / scale
            dv = (v - c_q) / scale
            sx = cx + (co * du - si * dv)
            sy = cy + (si * du + co * dv)
            if not (6.0 <= sx <= W_SENSOR - 7.0 and 6.0 <= sy <= H_SENSOR - 7.0):
                raise ValueError(
                    f"Corner ({u},{v}) maps out of safe interior: ({sx:.2f}, {sy:.2f})"
                )

    mat = np.array(
        [
            [scale * co, scale * si, c_q - scale * (co * cx + si * cy)],
            [-scale * si, scale * co, c_q - scale * (-si * cx + co * cy)],
        ],
        dtype=np.float32,
    )
    q = cv2.warpAffine(
        sensor_640,
        mat,
        (QSZ, QSZ),
        flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_REFLECT_101,
    )
    if mirrored:
        q = np.fliplr(q).copy()
    return q


def main() -> None:
    assets_dir = TASK_DIR / "environment" / "assets"
    if assets_dir.exists():
        shutil.rmtree(assets_dir)
    ev_dir = assets_dir / "evidence"
    ff_dir = assets_dir / "flatfields"
    ev_dir.mkdir(parents=True, exist_ok=True)
    ff_dir.mkdir(parents=True, exist_ok=True)

    # 1. Write 16 lossless EXIF-stripped 640x640 grayscale flat-field calibration PNGs per camera
    flat_manifest: dict[str, list[str]] = {}
    for cam_id, dev_name in CAM_MAP.items():
        src_flats = sorted((RAW_ROOT / dev_name / "flat").glob("*.png"))[:16]
        if len(src_flats) < 16:
            raise RuntimeError(f"Expected >= 16 flats for {dev_name}, found {len(src_flats)}")
        cam_out = ff_dir / cam_id
        cam_out.mkdir(parents=True, exist_ok=True)
        used = []
        for idx, src in enumerate(src_flats, 1):
            g768 = cv2.imread(str(src), cv2.IMREAD_GRAYSCALE)
            if g768 is None or g768.shape != (768, 768):
                raise RuntimeError(f"Bad flat image {src}")
            g640 = g768[CROP_OFFSET : CROP_OFFSET + H_SENSOR, CROP_OFFSET : CROP_OFFSET + W_SENSOR]
            out_p = cam_out / f"flat_{idx:02d}.png"
            cv2.imwrite(str(out_p), g640, [cv2.IMWRITE_PNG_COMPRESSION, 9])
            used.append(src.stem)
        flat_manifest[cam_id] = used

    # 2. Write 12 similarity+chirality transformed 384x384 grayscale evidence PNGs & GT
    gt_evidence: dict[str, dict] = {}
    for eid, cam_id, nat_suf, cx, cy, scale, angle_deg, mirrored in EVIDENCE_SPECS:
        dev_name = CAM_MAP[cam_id]
        matches = list((RAW_ROOT / dev_name / "nat").glob(f"*_{nat_suf}.png"))
        if len(matches) != 1:
            raise RuntimeError(f"Expected 1 match for {dev_name} {nat_suf}, found {matches}")
        src = matches[0]
        g768 = cv2.imread(str(src), cv2.IMREAD_GRAYSCALE)
        if g768 is None or g768.shape != (768, 768):
            raise RuntimeError(f"Bad nat image {src}")
        g640 = g768[CROP_OFFSET : CROP_OFFSET + H_SENSOR, CROP_OFFSET : CROP_OFFSET + W_SENSOR]
        q = forward_evidence(g640, cx, cy, scale, angle_deg, mirrored)
        out_p = ev_dir / f"{eid}.png"
        cv2.imwrite(str(out_p), q, [cv2.IMWRITE_PNG_COMPRESSION, 9])
        gt_evidence[eid] = {
            "camera_id": cam_id,
            "source_device": dev_name,
            "source_image": src.stem,
            "mirrored": mirrored,
            "angle_deg": angle_deg,
            "scale": scale,
            "center_xy": [cx, cy],
        }

    gt_doc = {
        "task_id": "forensics-prnu-sensor-001",
        "sensor_window_hw": [H_SENSOR, W_SENSOR],
        "evidence_hw": [QSZ, QSZ],
        "cameras": {cam_id: {"source_device": dev, "flat_count": 16} for cam_id, dev in CAM_MAP.items()},
        "evidence": gt_evidence,
    }
    gt_path = TASK_DIR / "tests" / "gt.json"
    gt_path.write_text(json.dumps(gt_doc, indent=2) + "\n", encoding="utf-8")

    # Summary stats
    all_pngs = sorted(assets_dir.rglob("*.png"))
    total_bytes = sum(p.stat().st_size for p in all_pngs)
    print(f"Built {len(all_pngs)} PNG assets ({total_bytes / (1024 * 1024):.2f} MiB total)")
    print(f"First alphabetical asset: {all_pngs[0].relative_to(assets_dir)}")
    print(f"Wrote {gt_path}")


if __name__ == "__main__":
    main()
