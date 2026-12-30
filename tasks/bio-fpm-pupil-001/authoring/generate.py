#!/usr/bin/env python3
"""Byte-reproducible generator for bio-fpm-pupil-001.

Physically forward-simulates 36 multiplexed coded-LED FPM intensity frames
(K=4 mutually incoherent LEDs: 1 brightfield + 3 oblique) per slide from 6
real biological complex tissue fields (authoring/fields_256.npz) under:
  1. Strong 6-mode OSA/ANSI orthonormal Zernike pupil wavefront aberrations
  2. Unknown per-slide LED-array rotation angle theta_deg in [-16, +16] deg
     (exact unitary sub-pixel Fourier phase-ramp sub-aperture shifting)
  3. Unknown per-frame LED exposure / flux jitter g_m in [0.70, 1.30]
  4. Poisson photon shot noise (peak 40,000 photons), Gaussian read noise (3 e-),
     and lossless 16-bit PNG quantization scaled linearly per slide.

Outputs:
  - environment/assets/slide_01.png .. slide_06.png  (384x384 uint16 6x6 montages)
  - environment/assets/led_geometry.json             (optics, nominal shifts, patterns)
  - tests/gt.json                                    (ground-truth Zernikes + theta_deg)
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.io import loadmat
from scipy.ndimage import zoom

TASK_ROOT = Path(__file__).resolve().parent.parent
FIELDS_PATH = TASK_ROOT / "authoring" / "fields_256.npz"
ASSETS_DIR = TASK_ROOT / "environment" / "assets"
GT_PATH = TASK_ROOT / "tests" / "gt.json"

WAVELENGTH_M = 532e-9
OBJECTIVE_NA = 0.10
LR_PIXEL_SIZE_M = 1.845e-6
UPSAMPLE_RATIO = 4
LR_SIZE = 64
HR_SIZE = LR_SIZE * UPSAMPLE_RATIO  # 256
HR_PIXEL_SIZE_M = LR_PIXEL_SIZE_M / UPSAMPLE_RATIO
NA_PIX = OBJECTIVE_NA * (HR_SIZE * HR_PIXEL_SIZE_M) / WAVELENGTH_M  # 22.19548872180451

LED_GRID = 7
LED_STEP_PX = 12
LEDS_PER_PATTERN = 4
NUM_PATTERNS = 36
MONTAGE_COLS = 6
MONTAGE_ROWS = 6

THETA_BOUND_DEG = 16.0
GAIN_RANGE = (0.70, 1.30)
PEAK_PHOTONS = 40000.0
READ_NOISE_E = 3.0
TOLERANCE_RAD = 0.08
TOLERANCE_THETA_DEG = 0.5
MODE_NAMES = ["defocus", "astig_0", "astig_45", "coma_x", "coma_y", "spherical"]

UPSTREAM_SPECS = [
    ("slide_01", "blood_aberration.mat", (128, 128, 256)),
    ("slide_02", "bloodsmear_green.mat", (128, 128, 256)),
    ("slide_03", "HE_green.mat", (150, 150, 256)),
    ("slide_04", "IHC_green.mat", (150, 150, 256)),
    ("slide_05", "MouseKidney_green.mat", (100, 100, 256)),
    ("slide_06", "MouseKidney_green.mat", (440, 440, 256)),
]


def zernike_basis(size: int, na_pix: float) -> tuple[np.ndarray, np.ndarray]:
    """Compute the 6 OSA/ANSI orthonormal Zernike modes on the unit pupil disk."""
    yy, xx = np.mgrid[:size, :size]
    center = (size - 1) / 2.0
    x = (xx - center) / na_pix
    y = (yy - center) / na_pix
    r2 = x * x + y * y
    r = np.sqrt(r2)
    mask = r2 <= 1.0
    th = np.arctan2(y, x)
    modes = np.zeros((6, size, size), dtype=np.float64)
    modes[0] = np.sqrt(3.0) * (2.0 * r2 - 1.0)
    modes[1] = np.sqrt(6.0) * r2 * np.cos(2.0 * th)
    modes[2] = np.sqrt(6.0) * r2 * np.sin(2.0 * th)
    modes[3] = np.sqrt(8.0) * (3.0 * r2 * r - 2.0 * r) * np.cos(th)
    modes[4] = np.sqrt(8.0) * (3.0 * r2 * r - 2.0 * r) * np.sin(th)
    modes[5] = np.sqrt(5.0) * (6.0 * r2 * r2 - 6.0 * r2 + 1.0)
    modes *= mask[None, :, :]
    return modes, mask.astype(np.float64)


def build_led_shifts() -> list[list[int]]:
    """Return 49 nominal discrete Fourier-grid [dy, dx] shifts for the 7x7 LED array."""
    half = LED_GRID // 2
    return [
        [dy * LED_STEP_PX, dx * LED_STEP_PX]
        for dy in range(-half, half + 1)
        for dx in range(-half, half + 1)
    ]


def rotated_shifts(shifts: list[list[int]], theta_deg: float) -> list[tuple[float, float]]:
    """Rotate nominal [dy, dx] Fourier shifts by theta_deg (dy' = cos*dy - sin*dx, dx' = sin*dy + cos*dx)."""
    th = np.deg2rad(theta_deg)
    ct, st = float(np.cos(th)), float(np.sin(th))
    return [(ct * dy - st * dx, st * dy + ct * dx) for dy, dx in shifts]


def extract_subaperture(o_ft: np.ndarray, dy: float, dx: float, lr_size: int = LR_SIZE) -> np.ndarray:
    """Extract a 64x64 sub-aperture at continuous shift (dy, dx) via unitary phase-ramp interpolation."""
    hr_size = o_ft.shape[0]
    cy = hr_size // 2
    cx = hr_size // 2
    half = lr_size // 2
    iy = int(np.floor(dy + 0.5))
    ix = int(np.floor(dx + 0.5))
    fy = dy - iy
    fx = dx - ix
    y0, y1 = cy + iy - half, cy + iy + half
    x0, x1 = cx + ix - half, cx + ix + half
    if not (0 <= y0 and y1 <= hr_size and 0 <= x0 and x1 <= hr_size):
        raise ValueError(f"Rotated LED shift {(dy, dx)} exceeds HR Fourier grid")
    patch = o_ft[y0:y1, x0:x1]
    if abs(fy) < 1e-12 and abs(fx) < 1e-12:
        return patch
    yy_l, xx_l = np.mgrid[:lr_size, :lr_size]
    ramp = np.exp(-2j * np.pi * (fy * (yy_l - half) + fx * (xx_l - half)) / lr_size)
    sp = np.fft.ifft2(np.fft.ifftshift(patch), norm="ortho") * ramp
    return np.fft.fftshift(np.fft.fft2(sp, norm="ortho"))


def generate_patterns(shifts: list[list[int]], slide_idx: int) -> list[list[int]]:
    """Generate deterministic K-LED multiplexed patterns (1 brightfield + 3 oblique)."""
    bf_ids = [idx for idx, (dy, dx) in enumerate(shifts) if dy * dy + dx * dx <= NA_PIX * NA_PIX]
    ob_ids = [idx for idx in range(len(shifts)) if idx not in bf_ids]
    rng = np.random.default_rng(20261230 + slide_idx)
    while True:
        pats = []
        for _ in range(NUM_PATTERNS):
            b = int(rng.choice(bf_ids))
            osel = rng.choice(ob_ids, size=LEDS_PER_PATTERN - 1, replace=False).tolist()
            pats.append(sorted([b, *[int(x) for x in osel]]))
        covered = {j for p in pats for j in p}
        if len(covered) == len(shifts):
            return pats


def sample_ground_truth() -> tuple[dict[str, list[float]], dict[str, float]]:
    """Pre-registered Zernike vectors and LED-array rotation angles.

    slide_01 scales an unnormalized Zernike fit to UConn blood_aberration.mat (630 nm)
    by 1.35x and applies those rounded values as OSA/ANSI orthonormal coefficients at 532 nm.
    """
    zernikes: dict[str, list[float]] = {
        "slide_01": [2.16, -0.945, 0.108, 0.743, 0.23, -0.122],
    }
    rng = np.random.default_rng(20261231)
    ranges = [
        (1.65, 2.35),  # defocus
        (0.75, 1.35),  # astig_0
        (0.65, 1.25),  # astig_45
        (0.60, 1.10),  # coma_x
        (0.60, 1.10),  # coma_y
        (0.50, 0.90),  # spherical
    ]
    for s_idx in range(2, 7):
        sid = f"slide_{s_idx:02d}"
        vec = []
        for lo, hi in ranges:
            sign = -1.0 if rng.random() < 0.5 else 1.0
            vec.append(round(float(sign * rng.uniform(lo, hi)), 3))
        zernikes[sid] = vec

    rng_th = np.random.default_rng(20261232)
    thetas: dict[str, float] = {}
    for s_idx in range(1, 7):
        sid = f"slide_{s_idx:02d}"
        sign = -1.0 if rng_th.random() < 0.5 else 1.0
        # Draw |theta| in [4.5, 15.5] deg so every slide has nontrivial misalignment
        thetas[sid] = round(float(sign * rng_th.uniform(4.5, 15.5)), 2)
    return zernikes, thetas


def forward_mfpm_rotated(
    o_ft: np.ndarray,
    pupil: np.ndarray,
    patterns: list[list[int]],
    shifts_rot: list[tuple[float, float]],
    gains: np.ndarray,
) -> np.ndarray:
    """Incoherent sum of rotated coherent low-NA sub-aperture intensities with per-frame gain."""
    lr_size = pupil.shape[0]
    subaps = [extract_subaperture(o_ft, dy, dx, lr_size) for dy, dx in shifts_rot]
    stack = np.zeros((len(patterns), lr_size, lr_size), dtype=np.float64)
    for mi, leds in enumerate(patterns):
        acc = np.zeros((lr_size, lr_size), dtype=np.float64)
        for j in leds:
            u = np.fft.ifft2(np.fft.ifftshift(subaps[j] * pupil), norm="ortho")
            acc += u.real * u.real + u.imag * u.imag
        stack[mi] = gains[mi] * acc
    return stack


def pack_montage_u16(stack: np.ndarray) -> np.ndarray:
    """Pack 36 (64x64) frames into a 384x384 uint16 montage in row-major order."""
    peak = float(np.max(stack))
    if peak <= 0.0:
        raise ValueError("Non-positive frame stack maximum")
    scaled = np.clip(np.rint(stack * (65535.0 / peak)), 0, 65535).astype(np.uint16)
    canvas = np.zeros((MONTAGE_ROWS * LR_SIZE, MONTAGE_COLS * LR_SIZE), dtype=np.uint16)
    for mi in range(NUM_PATTERNS):
        rr = mi // MONTAGE_COLS
        cc = mi % MONTAGE_COLS
        canvas[rr * LR_SIZE : (rr + 1) * LR_SIZE, cc * LR_SIZE : (cc + 1) * LR_SIZE] = scaled[mi]
    return canvas


def _led_location(xstart: int = 18, ystart: int = 20, arraysize: int = 15) -> tuple[np.ndarray, np.ndarray]:
    xorynode = np.zeros(70, dtype=int)
    xorynode[0] = 1
    dif, dj = 1, 1
    for i in range(1, 70):
        xorynode[i] = xorynode[i - 1] + dif
        if dj < 2:
            dj += 1
        else:
            dif += 1
            dj = 1
    xl = np.zeros(arraysize * arraysize, dtype=int)
    yl = np.zeros(arraysize * arraysize, dtype=int)
    xl[0], yl[0] = xstart, ystart
    xy_order = 2
    for i in range(1, arraysize * arraysize):
        if (i + 1) > xorynode[xy_order - 1]:
            xy_order += 1
        if xy_order % 2 == 0:
            xl[i] = xl[i - 1] + int((-1) ** ((xy_order // 2) % 2 + 1))
            yl[i] = yl[i - 1]
        else:
            xl[i] = xl[i - 1]
            yl[i] = yl[i - 1] + int((-1) ** (((xy_order - 1) // 2) % 2 + 1))
    return xl - xstart, yl - ystart


def _k_vector(
    xi: np.ndarray,
    yi: np.ndarray,
    h_mm: float = 90.88,
    led_pitch_mm: float = 4.0,
    n_glass: float = 1.52,
    t_mm: float = 1.0,
    theta_deg: float = 0.0,
    xint: float = 0.0,
    yint: float = 0.0,
) -> tuple[np.ndarray, np.ndarray]:
    kx = np.zeros(len(xi), dtype=np.float64)
    ky = np.zeros(len(xi), dtype=np.float64)
    th = np.deg2rad(theta_deg)
    for idx in range(len(xi)):
        x0 = xint + xi[idx] * led_pitch_mm
        y0 = yint + yi[idx] * led_pitch_mm
        x1 = x0 * np.cos(th) - y0 * np.sin(th)
        y1 = x0 * np.sin(th) + y0 * np.cos(th)
        dist = float(np.hypot(x1, y1))
        thetal = float(np.arctan2(y1, x1))
        if dist < 1e-12:
            continue
        xoff = 0.0
        thetag = -np.arcsin(dist / np.hypot(dist, h_mm) / n_glass)
        xc = t_mm * np.tan(thetag)
        xoff -= xc
        for _ in range(30):
            if abs(xc) <= 0.001:
                break
            thetag = -np.arcsin((dist - xoff) / np.hypot(dist - xoff, h_mm) / n_glass)
            xc = xoff + t_mm * np.tan(thetag)
            xoff -= xc
        nat = abs(np.sin(np.arcsin((dist - xoff) / np.hypot(dist - xoff, h_mm))))
        kx[idx] = -nat * np.cos(thetal)
        ky[idx] = -nat * np.sin(thetal)
    return kx, ky


def _reconstruct_upstream_mat(mat_path: Path, loops: int = 6) -> np.ndarray:
    xi, yi = _led_location()
    data = loadmat(str(mat_path))
    im = data["imlow_HDR"].astype(np.float64)
    kx, ky = _k_vector(
        xi,
        yi,
        theta_deg=float(np.squeeze(data["theta"])),
        xint=float(np.squeeze(data["xint"])),
        yint=float(np.squeeze(data["yint"])),
    )
    wlen = float(np.squeeze(data["wlength"]))
    z = float(np.squeeze(data["z"]))
    ab = data["aberration"] if np.any(data["aberration"] != 0) else None
    m1, n1, num = im.shape
    pratio = 4
    m, n = pratio * m1, pratio * n1
    spsize = 1.845e-6
    psize = spsize / pratio
    na = 0.1
    k0 = 2.0 * np.pi / wlen
    kx_k, ky_k = k0 * kx, k0 * ky
    dkx = 2.0 * np.pi / (psize * n)
    dky = 2.0 * np.pi / (psize * m)
    kx2 = np.linspace(-np.pi / psize, np.pi / psize, n)
    ky2 = np.linspace(-np.pi / psize, np.pi / psize, m)
    kxm, kym = np.meshgrid(kx2, ky2)
    kzm = np.sqrt((k0 * k0 - kxm * kxm - kym * kym).astype(np.complex128))
    h2 = np.exp(1j * z * np.real(kzm)) * np.exp(-abs(z) * np.abs(np.imag(kzm)))
    cy = int(round((m + 1) / 2.0 - (m1 - 1) / 2.0)) - 1
    cx = int(round((n + 1) / 2.0 - (n1 - 1) / 2.0)) - 1
    mm1, nn1 = np.meshgrid(np.arange(1, n1 + 1), np.arange(1, m1 + 1))
    nafilx = na * (1.0 / wlen) * n * psize
    nafily = na * (1.0 / wlen) * m * psize
    pmask = (((nn1 - (m1 + 1) / 2.0) / nafily) ** 2 + ((mm1 - (n1 + 1) / 2.0) / nafilx) ** 2 <= 1.0).astype(
        np.float64
    )
    pupil = ab.astype(np.complex128).copy() if ab is not None else pmask * h2[cy : cy + m1, cx : cx + n1]
    amp = np.maximum(im, 0.0).copy()
    him_ft = np.fft.fftshift(np.fft.fft2(zoom(amp.sum(axis=2), pratio, order=1).astype(np.complex128)))
    for lp in range(loops):
        for i3 in range(num):
            kxc = int(round((n + 1) / 2.0 - kx_k[i3] / dkx)) - 1
            kyc = int(round((m + 1) / 2.0 - ky_k[i3] / dky)) - 1
            kyl = int(round(kyc - (m1 - 1) / 2.0))
            kxl = int(round(kxc - (n1 - 1) / 2.0))
            oj = him_ft[kyl : kyl + m1, kxl : kxl + n1]
            low_ft = oj * pupil
            im_low = np.fft.ifft2(np.fft.ifftshift(low_ft))
            if lp >= 2:
                amp[:, :, i3] *= float(np.mean(np.abs(im_low))) / (float(np.mean((pratio**2) * amp[:, :, i3])) + 1e-12)
            im_new = (pratio**2) * amp[:, :, i3] * np.exp(1j * np.angle(im_low))
            dft = np.fft.fftshift(np.fft.fft2(im_new)) - low_ft
            him_ft[kyl : kyl + m1, kxl : kxl + n1] = oj + np.conj(pupil) * dft / (float(np.max(np.abs(pupil) ** 2)) + 1e-12)
            if lp >= 2:
                pupil = pupil + np.conj(oj) * dft / (float(np.max(np.abs(oj) ** 2)) + 1e-12)
    return np.fft.ifft2(np.fft.ifftshift(him_ft))


def rebuild_fields_npz(mat_dir: Path) -> None:
    cache: dict[str, np.ndarray] = {}
    out: dict[str, np.ndarray] = {}
    for sid, fname, (y0, x0, sz) in UPSTREAM_SPECS:
        if fname not in cache:
            cache[fname] = _reconstruct_upstream_mat(mat_dir / fname, loops=6)
        raw = cache[fname][y0 : y0 + sz, x0 : x0 + sz]
        amp = np.abs(raw)
        amp = np.clip(amp / (float(np.percentile(amp, 99.0)) + 1e-12), 0.08, 1.0)
        ph = np.angle(np.exp(1j * (np.angle(raw) - float(np.median(np.angle(raw))))))
        out[sid] = (amp * np.exp(1j * ph)).astype(np.complex64)
    np.savez_compressed(str(FIELDS_PATH), **out)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rebuild-fields", type=Path, default=None, help="Directory holding upstream UConn .mat files")
    args = parser.parse_args()

    if args.rebuild_fields is not None:
        rebuild_fields_npz(args.rebuild_fields)

    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    fields = np.load(str(FIELDS_PATH))
    z_basis, pmask = zernike_basis(LR_SIZE, NA_PIX)
    shifts = build_led_shifts()
    zernikes, thetas = sample_ground_truth()
    mask_bool = pmask > 0.5

    patterns_by_slide: dict[str, list[list[int]]] = {}
    for s_idx in range(1, 7):
        sid = f"slide_{s_idx:02d}"
        c_true = np.asarray(zernikes[sid], dtype=np.float64)
        th_true = thetas[sid]
        pats = generate_patterns(shifts, s_idx)
        patterns_by_slide[sid] = pats

        phase = np.tensordot(c_true, z_basis, axes=(0, 0))
        pv_rad = float(phase[mask_bool].max() - phase[mask_bool].min())
        rms_rad = float(np.std(phase[mask_bool]))

        gain_rng = np.random.default_rng(88000 + s_idx)
        gains = gain_rng.uniform(GAIN_RANGE[0], GAIN_RANGE[1], size=NUM_PATTERNS)

        o_true = fields[sid].astype(np.complex128)
        o_ft = np.fft.fftshift(np.fft.fft2(o_true, norm="ortho"))
        pupil = pmask * np.exp(1j * phase)
        clean = forward_mfpm_rotated(o_ft, pupil, pats, rotated_shifts(shifts, th_true), gains)

        noise_rng = np.random.default_rng(77000 + s_idx)
        photons = clean * (PEAK_PHOTONS / float(np.max(clean)))
        noisy = noise_rng.poisson(np.maximum(photons, 0.0)).astype(np.float64) + noise_rng.normal(
            0.0, READ_NOISE_E, size=clean.shape
        )
        noisy = np.maximum(noisy, 0.0)
        montage = pack_montage_u16(noisy)
        out_png = ASSETS_DIR / f"{sid}.png"
        Image.fromarray(montage).save(out_png, format="PNG")
        digest = hashlib.sha256(out_png.read_bytes()).hexdigest()[:12]
        print(
            f"{sid}: th={th_true:+6.2f}deg | pv={pv_rad/(2*np.pi):.3f}wv ({pv_rad:.2f}rad) "
            f"rms={rms_rad/(2*np.pi):.3f}wv | c={c_true.tolist()} | bytes={out_png.stat().st_size} sha={digest}"
        )

    geometry = {
        "wavelength_m": WAVELENGTH_M,
        "objective_na": OBJECTIVE_NA,
        "lr_pixel_size_m": LR_PIXEL_SIZE_M,
        "upsample_ratio": UPSAMPLE_RATIO,
        "hr_size": HR_SIZE,
        "lr_size": LR_SIZE,
        "na_radius_px": NA_PIX,
        "fft_norm": "ortho",
        "montage_grid": [MONTAGE_ROWS, MONTAGE_COLS],
        "montage_order": "row_major",
        "zernike_order": MODE_NAMES,
        "zernike_convention": "OSA/ANSI orthonormal",
        "rotation_formula": "dy_rot = cos(theta)*dy - sin(theta)*dx; dx_rot = sin(theta)*dy + cos(theta)*dx",
        "theta_bounds_deg": [-THETA_BOUND_DEG, THETA_BOUND_DEG],
        "frame_gain_range": list(GAIN_RANGE),
        "led_shifts_yx_px": shifts,
        "patterns": patterns_by_slide,
    }
    geom_path = ASSETS_DIR / "led_geometry.json"
    geom_path.write_text(json.dumps(geometry, indent=2) + "\n", encoding="utf-8")

    gt_doc = {
        "tolerance_rad": TOLERANCE_RAD,
        "tolerance_theta_deg": TOLERANCE_THETA_DEG,
        "zernike_order": MODE_NAMES,
        "slides": {
            sid: {"zernike_rad": zernikes[sid], "theta_deg": thetas[sid]}
            for sid in sorted(zernikes)
        },
    }
    GT_PATH.write_text(json.dumps(gt_doc, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {geom_path.name} ({geom_path.stat().st_size} B) and gt.json ({GT_PATH.stat().st_size} B)")


if __name__ == "__main__":
    main()
