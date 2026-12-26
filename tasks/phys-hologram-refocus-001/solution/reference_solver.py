#!/usr/bin/env python3
"""Independent computational-optics reference solver for phys-hologram-refocus-001.

Reads ONLY the workspace assets (optics.json and holo_*.png), reconstructs each
hologram's complex object-plane wavefront via Angular Spectrum backpropagation
with iterative Latychevskaia-Fink / Gerchberg-Saxton twin-image suppression,
segments all hidden elliptical micro-objects from the refocused phase map, and
writes /workspace/answer.json.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from scipy import ndimage


def asm_propagate(field: np.ndarray, z_m: float, wavelength_m: float, pixel_pitch_m: float) -> np.ndarray:
    """Exact scalar Angular Spectrum Method (periodic 2D DFT on native grid)."""
    height, width = field.shape
    fx = np.fft.fftfreq(width, d=pixel_pitch_m)
    fy = np.fft.fftfreq(height, d=pixel_pitch_m)
    fx_grid, fy_grid = np.meshgrid(fx, fy)
    k0 = 2.0 * np.pi / wavelength_m
    radicand = 1.0 - (wavelength_m * fx_grid) ** 2 - (wavelength_m * fy_grid) ** 2
    propagating = radicand >= 0.0
    kz = np.zeros_like(radicand, dtype=np.float64)
    kz[propagating] = k0 * np.sqrt(radicand[propagating])
    transfer = np.zeros_like(radicand, dtype=np.complex128)
    transfer[propagating] = np.exp(1j * kz[propagating] * z_m)
    return np.fft.ifft2(np.fft.fft2(field) * transfer)


def reconstruct_object_field(
    intensity: np.ndarray,
    z_m: float,
    wavelength_m: float,
    pixel_pitch_m: float,
    iterations: int = 25,
) -> np.ndarray:
    """Backpropagate sensor intensity and suppress twin-image artifacts iteratively."""
    intensity_pos = np.maximum(intensity.astype(np.float64), 0.0)
    mean_i = float(np.mean(intensity_pos))
    if mean_i <= 0.0:
        raise ValueError("Hologram intensity has non-positive mean")
    amp_sensor = np.sqrt(intensity_pos / mean_i)

    # Initial single-shot Angular Spectrum backpropagation to object plane (z -> 0)
    u_obj = asm_propagate(amp_sensor, -z_m, wavelength_m, pixel_pitch_m)

    # Iterative twin-image suppression under weak-absorption positive-phase support
    for _ in range(iterations):
        amp_c = np.minimum(np.abs(u_obj), 1.0)
        phase_c = np.maximum(np.angle(u_obj), 0.0)
        u_constrained = amp_c * np.exp(1j * phase_c)
        u_det = asm_propagate(u_constrained, +z_m, wavelength_m, pixel_pitch_m)
        u_det_updated = amp_sensor * np.exp(1j * np.angle(u_det))
        u_obj = asm_propagate(u_det_updated, -z_m, wavelength_m, pixel_pitch_m)

    return u_obj


def measure_object_geometry(mask: np.ndarray, phase_map: np.ndarray, local_bg: float) -> dict:
    """Compute exact second-central-moment geometry and local phase excess."""
    ys, xs = np.where(mask)
    area = int(mask.sum())
    cy = float(ys.mean())
    cx = float(xs.mean())
    dy = ys - cy
    dx_p = xs - cx
    cov = np.array(
        [
            [np.mean(dx_p * dx_p), np.mean(dx_p * dy)],
            [np.mean(dx_p * dy), np.mean(dy * dy)],
        ],
        dtype=np.float64,
    )
    evals, evecs = np.linalg.eigh(cov)
    major = float(4.0 * np.sqrt(max(float(evals[1]), 1e-12)))
    minor = float(4.0 * np.sqrt(max(float(evals[0]), 1e-12)))
    vec = evecs[:, 1]
    orientation_deg = float(np.degrees(np.arctan2(vec[1], vec[0])) % 180.0)
    mean_phase = float(np.mean(phase_map[mask]) - local_bg)
    return {
        "centroid_x": round(cx, 4),
        "centroid_y": round(cy, 4),
        "area_px": area,
        "major_axis_px": round(major, 4),
        "minor_axis_px": round(minor, 4),
        "_aspect_ratio": major / max(minor, 1e-12),
        "_orientation_deg": round(orientation_deg, 4),
        "_mean_phase": mean_phase,
    }


def extract_objects_from_phase(phase_map: np.ndarray, smooth_sigma: float = 0.65) -> list[dict]:
    """Detect and refine isolated positive-phase micro-objects via local FWHM."""
    h, w = phase_map.shape
    sm = ndimage.gaussian_filter(phase_map, sigma=smooth_sigma) if smooth_sigma > 0.0 else phase_map.copy()
    med = float(np.median(sm))
    mad = float(np.median(np.abs(sm - med)) * 1.4826)

    # High-pass background estimate removes residual wide twin-image halos for seeding
    bg_halo = ndimage.gaussian_filter(sm, sigma=18.0)
    hp = sm - bg_halo
    hp_med = float(np.median(hp))
    hp_mad = float(np.median(np.abs(hp - hp_med)) * 1.4826)

    seed_mask = (hp > hp_med + max(0.030, 4.5 * hp_mad)) & (sm > med + max(0.022, 3.0 * mad))
    seed_mask = ndimage.binary_opening(seed_mask, iterations=1)
    labels, num_seeds = ndimage.label(seed_mask)

    objects: list[dict] = []
    for cid in range(1, num_seeds + 1):
        seed = labels == cid
        if int(seed.sum()) < 25:
            continue
        ys0, xs0 = np.where(seed)
        y0, y1 = max(0, int(ys0.min()) - 12), min(h, int(ys0.max()) + 13)
        x0, x1 = max(0, int(xs0.min()) - 12), min(w, int(xs0.max()) + 13)

        patch = sm[y0:y1, x0:x1]
        seed_patch = seed[y0:y1, x0:x1]
        ring = ndimage.binary_dilation(seed_patch, iterations=8) & (~ndimage.binary_dilation(seed_patch, iterations=3))
        local_bg = float(np.median(patch[ring])) if int(ring.sum()) > 10 else med
        peak_val = float(np.percentile(patch[seed_patch], 90))
        half_thr = local_bg + 0.50 * (peak_val - local_bg)

        sub_lbl, _ = ndimage.label(patch > half_thr)
        overlap = sub_lbl[seed_patch]
        overlap = overlap[overlap > 0]
        if overlap.size == 0:
            continue
        best_lbl = int(np.bincount(overlap).argmax())

        refined = np.zeros_like(seed)
        refined[y0:y1, x0:x1] = sub_lbl == best_lbl
        refined = ndimage.binary_fill_holes(refined)
        if int(refined.sum()) < 40:
            continue

        objects.append(measure_object_geometry(refined, phase_map, local_bg))

    objects.sort(key=lambda o: (o["centroid_x"], o["centroid_y"]))
    return objects


def load_hologram_png(path: Path) -> np.ndarray:
    """Load lossless 16-bit single-channel grayscale hologram without truncation."""
    img = cv2.imread(str(path), cv2.IMREAD_UNCHANGED)
    if img is None:
        img = np.array(Image.open(path))
    if img.ndim != 2:
        raise ValueError(f"Expected 2D grayscale hologram in {path}, got shape {img.shape}")
    return img.astype(np.float64)


def solve_workspace(workspace: Path, output_path: Path) -> dict:
    optics = json.loads((workspace / "optics.json").read_text(encoding="utf-8"))
    wavelength_m = float(optics["wavelength_m"])
    pixel_pitch_m = float(optics["pixel_pitch_m"])
    z_m = float(optics["propagation_distance_m"])

    results_cases: dict[str, dict] = {}
    for entry in optics["cases"]:
        case_id = str(entry["case_id"])
        img_path = workspace / str(entry["filename"])
        intensity = load_hologram_png(img_path)

        u_obj = reconstruct_object_field(intensity, z_m, wavelength_m, pixel_pitch_m, iterations=25)
        phase_map = np.angle(u_obj)
        objs = extract_objects_from_phase(phase_map, smooth_sigma=0.65)
        if not objs:
            raise RuntimeError(f"No objects recovered for {case_id}")

        largest = max(objs, key=lambda o: o["area_px"])
        highest_phase = max(objs, key=lambda o: o["_mean_phase"])
        most_elongated = max(objs, key=lambda o: o["_aspect_ratio"])

        public_objs = [
            {
                "centroid_x": o["centroid_x"],
                "centroid_y": o["centroid_y"],
                "area_px": o["area_px"],
                "major_axis_px": o["major_axis_px"],
                "minor_axis_px": o["minor_axis_px"],
            }
            for o in objs
        ]

        results_cases[case_id] = {
            "object_count": len(public_objs),
            "total_object_area_px": int(sum(o["area_px"] for o in public_objs)),
            "largest_area_centroid": [largest["centroid_x"], largest["centroid_y"]],
            "highest_phase_centroid": [highest_phase["centroid_x"], highest_phase["centroid_y"]],
            "most_elongated_centroid": [most_elongated["centroid_x"], most_elongated["centroid_y"]],
            "most_elongated_orientation_deg": most_elongated["_orientation_deg"],
            "objects": public_objs,
        }

    answer = {"cases": results_cases}
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(answer, indent=2) + "\n", encoding="utf-8")
    return answer


def main() -> None:
    parser = argparse.ArgumentParser(description="Reference computational-optics solver for phys-hologram-refocus-001")
    parser.add_argument("--workspace", type=Path, default=Path("/workspace"), help="Workspace directory containing optics.json and holo_*.png")
    parser.add_argument("--output", type=Path, default=None, help="Output answer.json path (default: <workspace>/answer.json)")
    args = parser.parse_args()
    out_path = args.output if args.output is not None else (args.workspace / "answer.json")
    solve_workspace(args.workspace, out_path)


if __name__ == "__main__":
    main()
