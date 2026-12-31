#!/usr/bin/env python3
"""Reproducible Mitsuba 3 physically-based optical renderer & ground-truth generator
for VLE task `phys-mirror-chamber-001` (v2 — Curved Articulating Multi-Mirror Chamber).

Physical setup:
- Four non-orthogonal convex circular-cylinder mirrors (M_L, M_BL, M_BR, M_R) of four
  distinct unknown curvature radii (82, 96, 88, 76 cm), mounted on motorized floor hinges
  along z = 0 around a speckled warm-grey terrazzo optical breadboard.
- Permanent 2x2 high-contrast bowtie fiducials on the z = 0 perimeter apron/rails (24 pts),
  four graduated brass vertical calibration posts (z = 4, 8, 12 cm), and eight permanent
  bowties on the top surface of the stationary matte black L-shaped optical hood (z = 18.2 cm),
  enabling zero-hidden-parameter camera calibration, blind curved-mirror reconstruction, and
  per-frame dynamic mirror tilt recovery purely from video pixels.
- Eight identical matte warm-stone ceramic cylindrical pucks (radius = 1.50 cm, height = 1.40 cm)
  with neutral chromaticity overlapping the speckled terrazzo floor luminance range:
  - t = 0.00-1.40 s: chamber open, mirrors static, pucks stationary displaying underlined cobalt
    numerals 1..8 (full terrazzo floor texture directly observable).
  - t = 1.40-2.25 s: numerals smoothly fade off into 8 visually identical unmarked pucks while
    the flush L-shaped matte optical hood lowers shut (blocking 100% of direct 0-bounce rays).
  - t = 2.25-14.00 s: all 4 curved mirrors continuously articulate smoothly on their floor
    hinges (non-periodic multi-harmonic tilt waves +/- 3.2..4.3 deg), destroying static
    background subtraction and static pixel-to-floor lookup tables while all 8 unmarked pucks
    weave continuously in tight collision-free grazing braids (min_sep >= 3.7 cm) across
    1st-, 2nd-, and 3rd-order curved reflections.
  - t = 14.00-15.00 s: mirrors and all 8 unmarked pucks rest stationary behind the closed hood.

Usage:
    python3 authoring/generate_task.py --preview
    python3 authoring/generate_task.py --full --spp 16
"""
from __future__ import annotations

import argparse
import json
import math
import subprocess
import tempfile
import time
from pathlib import Path

import cv2
import drjit as dr
import mitsuba as mi
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.interpolate import CubicSpline

# Physical scene constants (all lengths in cm)
WIDTH = 960
HEIGHT = 540
FPS = 24
DURATION_SEC = 15.0
N_FRAMES = int(round(DURATION_SEC * FPS))  # 360

CAM_POS = np.array([0.0, -58.0, 32.0], dtype=np.float64)
CAM_TARGET = np.array([0.0, 16.0, 15.0], dtype=np.float64)
CAM_UP = np.array([0.0, 0.0, 1.0], dtype=np.float64)
FOV_X_DEG = 64.0

PUCK_RADIUS = 1.50
PUCK_HEIGHT = 1.40
NUM_PUCKS = 8

# Asymmetric 4-mirror base hinge endpoints on z = 0
P0 = np.array([33.0,  0.0, 0.0])
P1 = np.array([20.0, 34.0, 0.0])
P2 = np.array([ 2.0, 42.0, 0.0])
P3 = np.array([-22.0, 36.0, 0.0])
P4 = np.array([-35.0,  1.0, 0.0])

# (name, p_bl, p_br, height_cm, base_tilt_deg, convex_cylinder_radius_cm)
MIRROR_BASE_SPECS = [
    ("M_L",  P3, P4, 44.0, 13.5, 82.0),
    ("M_BL", P2, P3, 44.0, 16.0, 96.0),
    ("M_BR", P1, P2, 44.0, 13.0, 88.0),
    ("M_R",  P0, P1, 44.0, 12.0, 76.0),
]

# Permanent optical bowtie fiducials on breadboard z = 0 (24 points)
FLOOR_FIDUCIAL_XY = [
    # Front apron (11 pts)
    (-25.0, -10.0), (-15.0, -10.0), (-5.0, -10.0), (5.0, -10.0), (15.0, -10.0), (25.0, -10.0),
    (-25.0,   0.0), (-15.0,   0.0), ( 0.0,  0.0), (15.0,  0.0), (25.0,   0.0),
    # Side rails (8 pts)
    (-21.0,   9.0), (-21.0,  16.0), (-21.0, 23.0), (-21.0, 30.0),
    ( 21.0,   9.0), ( 21.0,  16.0), ( 21.0, 23.0), ( 21.0, 30.0),
    # Rear rail (5 pts)
    (-16.0,  34.0), ( -8.0,  34.0), ( 0.0, 34.0), ( 8.0, 34.0), (16.0, 34.0),
]

# Stationary L-hood roof dimensions & 8 sleek top-surface calibration bowties (z = 18.2 cm)
ROOF_X_MIN, ROOF_X_MAX = -19.5, 19.5
ROOF_Y_MIN, ROOF_Y_MAX = 2.5, 24.0
ROOF_Z_TOP = 18.2

ROOF_FIDUCIAL_XY = [
    (-15.0,  6.5), (-5.0,  6.5), (5.0,  6.5), (15.0,  6.5),
    (-15.0, 20.5), (-5.0, 20.5), (5.0, 20.5), (15.0, 20.5),
]

# 4 vertical brass-banded calibration posts (z = 4, 8, 12 cm)
POST_XY = [(-25.0, -5.0), (25.0, -5.0), (-19.0, 34.0), (19.0, 34.0)]


def normalize(v: np.ndarray) -> np.ndarray:
    n = np.linalg.norm(v, axis=-1, keepdims=True)
    return v / np.maximum(n, 1e-12)


def mirror_tilt_deg(m_idx: int, t_sec: float) -> float:
    """Smooth C2 non-periodic multi-harmonic tilt articulation for each mirror on t in [2.25, 14.00]."""
    base_tilts = [m[4] for m in MIRROR_BASE_SPECS]
    if t_sec <= 2.25 or t_sec >= 14.00:
        return base_tilts[m_idx]
    u = (t_sec - 2.25) / (14.00 - 2.25)
    env = math.sin(math.pi * u) ** 2
    if m_idx == 0:  # M_L
        delta = 2.6 * math.sin(2.0 * math.pi * 1.35 * u + 0.3) + 1.1 * math.cos(2.0 * math.pi * 2.75 * u)
    elif m_idx == 1:  # M_BL
        delta = -3.2 * math.sin(2.0 * math.pi * 1.65 * u + 0.8) + 1.1 * math.sin(2.0 * math.pi * 3.10 * u)
    elif m_idx == 2:  # M_BR
        delta = 3.0 * math.cos(2.0 * math.pi * 1.45 * u + 0.5) - 1.2 * math.sin(2.0 * math.pi * 2.45 * u)
    else:  # M_R
        delta = -2.5 * math.sin(2.0 * math.pi * 1.55 * u + 1.2) + 1.1 * math.cos(2.0 * math.pi * 2.90 * u)
    return base_tilts[m_idx] + env * delta


class PlanarRectVec:
    def __init__(self, p_bl: np.ndarray, p_br: np.ndarray, height: float):
        self.p_bl = p_bl.astype(np.float64)
        self.horiz = normalize(p_br - p_bl)
        self.width = float(np.linalg.norm(p_br - p_bl))
        self.up_dir = np.array([0.0, 0.0, 1.0], dtype=np.float64)
        self.height = float(height)
        self.normal = normalize(np.cross(-self.horiz, self.up_dir))
        self.d = -float(np.dot(self.normal, self.p_bl))

    def intersect_vec(self, orig: np.ndarray, dirs: np.ndarray, t_max: np.ndarray):
        denom = dirs @ self.normal
        valid = np.abs(denom) > 1e-8
        t = np.where(valid, -(orig @ self.normal + self.d) / np.where(valid, denom, 1.0), 1e12)
        valid &= (t > 1e-2) & (t < t_max)
        hit = orig + t[:, None] * dirs
        rel = hit - self.p_bl[None, :]
        u = rel @ self.horiz
        v = rel @ self.up_dir
        valid &= (u >= -1e-4) & (u <= self.width + 1e-4) & (v >= -1e-4) & (v <= self.height + 1e-4)
        return valid, t


class ConvexCylMirrorVec:
    """Analytic convex circular-cylinder mirror hinged along its floor base chord (p_bl -> p_br)."""

    def __init__(self, name: str, p_bl: np.ndarray, p_br: np.ndarray, height: float, tilt_deg: float, radius: float):
        self.name = name
        self.p_bl = p_bl.astype(np.float64)
        self.p_br = p_br.astype(np.float64)
        self.mid = 0.5 * (self.p_bl + self.p_br)
        self.height = float(height)
        self.tilt_deg = float(tilt_deg)
        self.radius = float(radius)
        self.x_axis = normalize(self.p_br - self.p_bl)
        self.half_w = 0.5 * float(np.linalg.norm(self.p_br - self.p_bl))
        up0 = np.array([0.0, 0.0, 1.0])
        inward_h = normalize(np.cross(up0, self.x_axis))
        rad = math.radians(tilt_deg)
        self.y_axis = math.cos(rad) * up0 + math.sin(rad) * inward_h
        self.z_axis = normalize(np.cross(self.y_axis, self.x_axis))
        if float(np.dot(self.z_axis, np.array([0.0, 18.0, 5.0]) - self.mid)) < 0:
            self.z_axis = -self.z_axis
        self.cz = math.sqrt(self.radius ** 2 - self.half_w ** 2)
        self.R_lw = np.vstack([self.x_axis, self.y_axis, self.z_axis])
        self.axis_origin_w = self.mid - self.cz * self.z_axis

    def intersect_vec(self, orig: np.ndarray, dirs: np.ndarray, t_max: np.ndarray, one_sided: bool = True):
        o_l = (orig - self.axis_origin_w[None, :]) @ self.R_lw.T
        d_l = dirs @ self.R_lw.T
        a = d_l[:, 0] ** 2 + d_l[:, 2] ** 2
        b = 2.0 * (o_l[:, 0] * d_l[:, 0] + o_l[:, 2] * d_l[:, 2])
        c = o_l[:, 0] ** 2 + o_l[:, 2] ** 2 - self.radius ** 2
        disc = b * b - 4.0 * a * c
        has = (a > 1e-10) & (disc >= 0.0)
        sq = np.sqrt(np.maximum(disc, 0.0))
        denom = np.where(has, 2.0 * a, 1.0)
        t1 = np.where(has, (-b - sq) / denom, 1e12)
        t2 = np.where(has, (-b + sq) / denom, 1e12)
        best_t = np.full(len(orig), 1e12, dtype=np.float64)
        best_v = np.zeros(len(orig), dtype=bool)
        best_nl = np.zeros_like(orig)
        for tc in (t1, t2):
            ok = has & (tc > 1e-2) & (tc < t_max) & (tc < best_t)
            pl = o_l + tc[:, None] * d_l
            ok &= (
                (pl[:, 2] >= self.cz - 1e-4)
                & (np.abs(pl[:, 0]) <= self.half_w + 1e-4)
                & (pl[:, 1] >= -1e-4)
                & (pl[:, 1] <= self.height + 1e-4)
            )
            nl = np.stack([pl[:, 0] / self.radius, np.zeros(len(orig)), pl[:, 2] / self.radius], axis=1)
            if one_sided:
                ok &= (np.sum(d_l * nl, axis=1) < -1e-7)
            best_t = np.where(ok, tc, best_t)
            best_nl = np.where(ok[:, None], nl, best_nl)
            best_v |= ok
        hit = orig + best_t[:, None] * dirs
        n_w = best_nl @ self.R_lw
        return best_v, best_t, hit, n_w


def build_analytic_mirrors(t_sec: float) -> list[ConvexCylMirrorVec]:
    return [
        ConvexCylMirrorVec(name, p_bl, p_br, mh, mirror_tilt_deg(i, t_sec), rad)
        for i, (name, p_bl, p_br, mh, _, rad) in enumerate(MIRROR_BASE_SPECS)
    ]


def generate_choreography() -> tuple[np.ndarray, np.ndarray]:
    """Generate 360-frame C2 smooth collision-free tightly braided choreography for 8 pucks.

    - All 8 pucks finish >= 8.5 cm away from their start slots.
    - All 8 pucks execute tight grazing braids (min_sep ~ 3.75 cm vs 3.00 cm diameter) across
      both the front arena and the rear 2nd/3rd-order-only corridor/corners while the 4 curved
      mirrors continuously articulate.
    - At final rest (t = 14.00-15.00 s), pucks 2, 4, and 8 rest strictly in 2nd/3rd-order-ONLY zones!
    """
    t_knots = np.array([2.25, 3.85, 5.50, 7.15, 8.85, 10.55, 12.25, 14.00], dtype=np.float64)
    wp = [
        # Puck 1: front-left -> rear-center 2nd-only -> rear-right -> front-center -> ends mid-right
        [(-12.0, 11.5), (-2.0, 25.5), (12.8, 26.5), (11.5, 17.0), (1.0, 12.0), (-11.5, 22.0), (-2.0, 26.5), (10.4, 14.0)],
        # Puck 2: front-mid-left -> rear-right -> rear-left -> front-right -> ends strictly 2nd-ONLY rear-center!
        [(-4.0, 11.0), (8.0, 16.5), (-2.2, 26.8), (-13.2, 27.0), (-4.0, 17.5), (9.5, 12.5), (2.0, 21.5), (-2.2, 27.2)],
        # Puck 3: front-mid-right -> far-right -> rear-center -> front-left -> ends mid-left
        [(4.0, 11.5), (13.0, 20.5), (2.5, 24.5), (-10.0, 13.5), (-1.5, 25.5), (12.8, 26.8), (3.0, 16.0), (-7.2, 12.4)],
        # Puck 4: front-right -> rear-center -> rear-left -> front-right -> ends strictly 2nd-ONLY rear-left corner!
        [(12.0, 12.0), (2.5, 25.0), (-9.0, 27.0), (2.5, 16.5), (13.2, 26.5), (1.5, 22.5), (-8.5, 26.8), (-13.4, 27.1)],
        # Puck 5: rear-left -> front-mid -> rear-right -> rear-center -> ends front-center
        [(-11.5, 22.5), (-2.0, 13.0), (11.5, 14.5), (0.5, 26.8), (-12.8, 26.8), (-2.5, 15.0), (-11.5, 12.0), (1.2, 11.6)],
        # Puck 6: rear-mid-left -> front-left -> front-right -> rear-left -> ends mid-right-rear
        [(-3.5, 23.0), (-12.5, 17.5), (-2.5, 11.5), (12.5, 13.5), (1.5, 21.5), (-13.0, 27.0), (-3.5, 19.0), (6.4, 20.6)],
        # Puck 7: rear-mid-right -> rear-left -> front-left -> rear-right -> ends front-right
        [(4.5, 22.5), (-12.5, 27.0), (-12.5, 15.5), (-1.8, 24.0), (10.5, 26.8), (11.5, 15.5), (1.0, 11.2), (-12.4, 15.2)],
        # Puck 8: rear-right -> center swirl -> front-left -> rear-center -> ends strictly 2nd-ONLY rear-right corner!
        [(11.8, 23.0), (1.5, 17.5), (12.5, 26.8), (-4.0, 15.5), (-12.0, 11.8), (-1.8, 26.8), (8.5, 21.0), (13.6, 26.9)],
    ]

    ts = np.arange(N_FRAMES, dtype=np.float64) / FPS
    pos = np.zeros((N_FRAMES, NUM_PUCKS, 2), dtype=np.float64)
    for p in range(NUM_PUCKS):
        pts = np.array(wp[p], dtype=np.float64)
        cs_x = CubicSpline(t_knots, pts[:, 0], bc_type="clamped")
        cs_y = CubicSpline(t_knots, pts[:, 1], bc_type="clamped")
        for fi, t in enumerate(ts):
            if t <= 2.25:
                pos[fi, p] = pts[0]
            elif t >= 14.00:
                pos[fi, p] = pts[-1]
            else:
                pos[fi, p, 0] = float(cs_x(t))
                pos[fi, p, 1] = float(cs_y(t))

    # Enforce collision-free tight grazing separation (min_sep >= 3.75 cm, puck diam = 3.00 cm)
    target_sep = 3.75
    for _ in range(220):
        worst_d = 999.0
        worst_info = None
        for fi in range(54, 336):
            for i in range(NUM_PUCKS):
                for j in range(i + 1, NUM_PUCKS):
                    d = float(np.linalg.norm(pos[fi, i] - pos[fi, j]))
                    if d < worst_d:
                        worst_d = d
                        worst_info = (fi, i, j)
        if worst_d >= target_sep:
            break
        fi, i, j = worst_info
        diff = pos[fi, i] - pos[fi, j]
        dir_v = diff / max(float(np.linalg.norm(diff)), 1e-4)
        sigma = 9.0
        idx = np.arange(N_FRAMES, dtype=np.float64)
        env = np.exp(-0.5 * ((idx - fi) / sigma) ** 2)
        env[:54] = 0.0
        env[336:] = 0.0
        fade = np.minimum(np.clip((idx - 54.0) / 10.0, 0, 1), np.clip((335.0 - idx) / 10.0, 0, 1))
        env *= fade * fade * (3.0 - 2.0 * fade)
        bump = 0.55 * (target_sep + 0.10 - worst_d)
        pos[:, i, :] += bump * env[:, None] * dir_v[None, :]
        pos[:, j, :] -= bump * env[:, None] * dir_v[None, :]
        pos[:, :, 0] = np.clip(pos[:, :, 0], -14.2, 14.2)
        pos[:, :, 1] = np.clip(pos[:, :, 1], 10.2, 27.6)

    return ts, pos


def curved_mirror_mesh_data(p_bl, p_br, height, tilt_deg, radius, segs=64):
    """Exact (2*(segs+1), 3) vertices & smooth analytical unit normals for convex cylindrical mirror."""
    mid = 0.5 * (p_bl + p_br)
    x_axis = normalize(p_br - p_bl)
    half_w = 0.5 * float(np.linalg.norm(p_br - p_bl))
    up0 = np.array([0.0, 0.0, 1.0])
    inward_h = normalize(np.cross(up0, x_axis))
    rad = math.radians(tilt_deg)
    y_axis = math.cos(rad) * up0 + math.sin(rad) * inward_h
    z_axis = normalize(np.cross(y_axis, x_axis))
    if float(np.dot(z_axis, np.array([0.0, 18.0, 5.0]) - mid)) < 0:
        z_axis = -z_axis
    cz = math.sqrt(radius ** 2 - half_w ** 2)

    xs = np.linspace(-half_w, half_w, segs + 1)
    zs = np.sqrt(radius ** 2 - xs ** 2) - cz
    verts = []
    norms = []
    for xl, zl in zip(xs, zs):
        p_bot = mid + xl * x_axis + zl * z_axis
        p_top = p_bot + height * y_axis
        n_w = normalize((xl / radius) * x_axis + ((zl + cz) / radius) * z_axis)
        verts.append(p_bot)
        verts.append(p_top)
        norms.append(n_w)
        norms.append(n_w)
    return np.array(verts, dtype=np.float64), np.array(norms, dtype=np.float64)


def curved_backing_verts(verts: np.ndarray, norms: np.ndarray, thick: float = 1.4) -> np.ndarray:
    front = verts - 0.12 * norms
    back = verts - thick * norms
    return np.vstack([front, back])


def write_obj_curved_mirror(path: Path, verts: np.ndarray, norms: np.ndarray, segs: int = 64) -> None:
    lines = [f"v {p[0]:.6f} {p[1]:.6f} {p[2]:.6f}" for p in verts]
    lines += [f"vn {n[0]:.6f} {n[1]:.6f} {n[2]:.6f}" for n in norms]
    for k in range(segs):
        b0, t0 = 2 * k + 1, 2 * k + 2
        b1, t1 = 2 * (k + 1) + 1, 2 * (k + 1) + 2
        lines.append(f"f {b0}//{b0} {t0}//{t0} {b1}//{b1}")
        lines.append(f"f {t0}//{t0} {t1}//{t1} {b1}//{b1}")
    path.write_text("\n".join(lines) + "\n")


def write_obj_curved_backing(path: Path, verts: np.ndarray, norms: np.ndarray, segs: int = 64, thick: float = 1.4) -> None:
    all_v = curved_backing_verts(verts, norms, thick=thick)
    n_f = len(verts)
    lines = [f"v {p[0]:.6f} {p[1]:.6f} {p[2]:.6f}" for p in all_v]
    for k in range(segs):
        b0, t0, b1, t1 = 2*k+1, 2*k+2, 2*(k+1)+1, 2*(k+1)+2
        bb0, bt0, bb1, bt1 = b0+n_f, t0+n_f, b1+n_f, t1+n_f
        lines.append(f"f {b0} {t0} {b1}"); lines.append(f"f {t0} {t1} {b1}")
        lines.append(f"f {bb0} {bb1} {bt0}"); lines.append(f"f {bt0} {bb1} {bt1}")
        lines.append(f"f {t0} {bt0} {t1}"); lines.append(f"f {bt0} {bt1} {t1}")
    lines.append(f"f 1 {1+n_f} 2"); lines.append(f"f 2 {1+n_f} {2+n_f}")
    eb, et = 2*segs+1, 2*segs+2
    lines.append(f"f {eb} {et} {eb+n_f}"); lines.append(f"f {et} {et+n_f} {eb+n_f}")
    path.write_text("\n".join(lines) + "\n")


def write_obj_quad(path: Path, verts: np.ndarray) -> None:
    lines = [f"v {p[0]:.6f} {p[1]:.6f} {p[2]:.6f}" for p in verts]
    lines += ["vt 0 0", "vt 1 0", "vt 1 1", "vt 0 1", "f 1/1 2/2 3/3", "f 1/1 3/3 4/4"]
    path.write_text("\n".join(lines) + "\n")


def write_obj_box(path: Path, xmin, xmax, ymin, ymax, zmin, zmax) -> None:
    pts = [
        (xmin, ymin, zmin), (xmax, ymin, zmin), (xmax, ymax, zmin), (xmin, ymax, zmin),
        (xmin, ymin, zmax), (xmax, ymin, zmax), (xmax, ymax, zmax), (xmin, ymax, zmax),
    ]
    tris = [
        (1, 3, 2), (1, 4, 3), (5, 6, 7), (5, 7, 8),
        (1, 2, 6), (1, 6, 5), (3, 4, 8), (3, 8, 7),
        (4, 1, 5), (4, 5, 8), (2, 3, 7), (2, 7, 6),
    ]
    lines = [f"v {x:.6f} {y:.6f} {z:.6f}" for x, y, z in pts]
    lines += [f"f {a} {b} {c}" for a, b, c in tris]
    path.write_text("\n".join(lines) + "\n")


def write_obj_cylinder_side(path: Path, radius: float, height: float, segs: int = 36) -> None:
    lines = []
    for k in range(segs):
        ang = 2.0 * math.pi * k / segs
        x, y = radius * math.cos(ang), radius * math.sin(ang)
        lines.append(f"v {x:.6f} {y:.6f} 0.0")
        lines.append(f"v {x:.6f} {y:.6f} {height:.6f}")
    for k in range(segs):
        b0, t0 = 2*k+1, 2*k+2
        b1, t1 = 2*((k+1)%segs)+1, 2*((k+1)%segs)+2
        lines.append(f"f {b0} {b1} {t1}"); lines.append(f"f {b0} {t1} {t0}")
    path.write_text("\n".join(lines) + "\n")


def write_obj_puck_cap(path: Path, radius: float, z: float, segs: int = 36) -> None:
    lines = [f"v 0.0 0.0 {z:.6f}", "vt 0.5 0.5"]
    for k in range(segs):
        ang = 2.0 * math.pi * k / segs
        lines.append(f"v {radius * math.cos(ang):.6f} {radius * math.sin(ang):.6f} {z:.6f}")
        lines.append(f"vt {0.5 + 0.5 * math.cos(ang):.6f} {0.5 + 0.5 * math.sin(ang):.6f}")
    for k in range(segs):
        i1 = 2 + k
        i2 = 2 + ((k + 1) % segs)
        lines.append(f"f 1/1 {i1}/{i1} {i2}/{i2}")
    path.write_text("\n".join(lines) + "\n")


def generate_floor_texture(out_path: Path) -> None:
    """Crisp speckled warm-grey architectural terrazzo arena + dark-slate calibration perimeter."""
    tw, th = 2800, 2340
    rng = np.random.default_rng(2027)
    base = np.zeros((th, tw, 3), dtype=np.float32)
    base[:, :, 0] = 42.0
    base[:, :, 1] = 43.0
    base[:, :, 2] = 46.0
    grain = cv2.GaussianBlur(rng.normal(0.0, 4.0, (th // 4, tw // 4)).astype(np.float32), (5, 5), 1.0)
    grain = cv2.resize(grain, (tw, th), interpolation=cv2.INTER_LINEAR)
    img_arr = np.clip(base + grain[:, :, None], 0, 255).astype(np.uint8)
    img = Image.fromarray(img_arr, mode="RGB")
    dr = ImageDraw.Draw(img)

    def w2p(wx: float, wy: float) -> tuple[int, int]:
        u = (wx + 45.0) / 90.0
        v = (50.0 - wy) / 75.0
        return int(round(u * tw)), int(round(v * th))

    # Speckled architectural terrazzo inner arena (x in [-17.5, 17.5], y in [6.5, 31.5])
    a0, a1 = w2p(-17.5, 31.5), w2p(17.5, 6.5)
    dr.rectangle([a0[0], a0[1], a1[0], a1[1]], fill=(76, 74, 71))

    # Fine-to-medium neutral granite chips (42..196) matching puck chromaticity & bracketing puck brightness (~170)
    chip_palette = [
        (42, 41, 40), (54, 53, 51), (66, 65, 62), (96, 94, 90),
        (128, 125, 120), (156, 152, 146), (186, 182, 174), (198, 194, 185),
    ]
    for _ in range(950):
        cx = float(rng.uniform(-17.2, 17.2))
        cy = float(rng.uniform(6.8, 31.2))
        rad_cm = float(rng.uniform(0.26, 0.92))
        n_v = int(rng.integers(5, 8))
        angs = np.sort(rng.uniform(0.0, 2.0 * math.pi, size=n_v))
        poly = [w2p(cx + rad_cm * float(rng.uniform(0.55, 1.15)) * math.cos(a),
                    cy + rad_cm * float(rng.uniform(0.55, 1.15)) * math.sin(a)) for a in angs]
        dr.polygon(poly, fill=chip_palette[int(rng.integers(0, len(chip_palette)))])

    dr.rectangle([a0[0], a0[1], a1[0], a1[1]], outline=(145, 143, 139), width=3)

    # Engraved front metric grid (5 cm spacing)
    for x in range(-30, 35, 5):
        p0, p1 = w2p(x, -16.0), w2p(x, 0.0)
        dr.line([p0, p1], fill=(228, 232, 236) if x == 0 else (148, 154, 162), width=6 if x == 0 else 3)
    for y in range(-15, 5, 5):
        p0, p1 = w2p(-30.0, y), w2p(30.0, y)
        dr.line([p0, p1], fill=(228, 232, 236) if y == 0 else (148, 154, 162), width=6 if y == 0 else 3)

    o0, ox, oy = w2p(0.0, -4.5), w2p(8.5, -4.5), w2p(0.0, 0.5)
    dr.line([o0, ox], fill=(238, 200, 76), width=8)
    dr.line([o0, oy], fill=(238, 200, 76), width=8)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 48)
        font_sm = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 38)
    except Exception:
        font = ImageFont.load_default(size=48)
        font_sm = ImageFont.load_default(size=38)
    dr.text(w2p(8.8, -3.5), "+X (cm)", fill=(242, 208, 92), font=font)
    dr.text(w2p(-5.6, -2.5), "+Y", fill=(242, 208, 92), font=font)
    for xv in (-20, -10, 10, 20):
        px, py = w2p(xv, -4.8)
        dr.text((px - 34, py - 10), f"{xv}", fill=(215, 220, 228), font=font_sm)

    # 24 permanent high-contrast 2x2 bowties on z = 0
    for fx, fy in FLOOR_FIDUCIAL_XY:
        r = 1.60
        x0, y0 = w2p(fx - r, fy + r)
        xm, ym = w2p(fx, fy)
        x1, y1 = w2p(fx + r, fy - r)
        dr.rectangle([x0 - 4, y0 - 4, x1 + 4, y1 + 4], fill=(12, 13, 15))
        dr.rectangle([x0, y0, xm, ym], fill=(242, 244, 247))
        dr.rectangle([xm, y0, x1, ym], fill=(16, 18, 21))
        dr.rectangle([x0, ym, xm, y1], fill=(16, 18, 21))
        dr.rectangle([xm, ym, x1, y1], fill=(242, 244, 247))

    img.transpose(Image.FLIP_TOP_BOTTOM).save(out_path)


def generate_roof_top_texture(out_path: Path) -> None:
    """Matte black L-hood top surface (z = 18.2 cm) carrying 8 sleek perimeter bowties."""
    tw, th = 1560, 860
    img = Image.new("RGB", (tw, th), (24, 26, 30))
    dr = ImageDraw.Draw(img)

    def r2p(wx: float, wy: float) -> tuple[int, int]:
        u = (wx - ROOF_X_MIN) / (ROOF_X_MAX - ROOF_X_MIN)
        v = (ROOF_Y_MAX - wy) / (ROOF_Y_MAX - ROOF_Y_MIN)
        return int(round(u * tw)), int(round(v * th))

    for fx, fy in ROOF_FIDUCIAL_XY:
        r = 1.45
        x0, y0 = r2p(fx - r, fy + r)
        xm, ym = r2p(fx, fy)
        x1, y1 = r2p(fx + r, fy - r)
        dr.rectangle([x0 - 3, y0 - 3, x1 + 3, y1 + 3], fill=(10, 11, 13))
        dr.rectangle([x0, y0, xm, ym], fill=(240, 242, 246))
        dr.rectangle([xm, y0, x1, ym], fill=(14, 16, 19))
        dr.rectangle([x0, ym, xm, y1], fill=(14, 16, 19))
        dr.rectangle([xm, ym, x1, y1], fill=(240, 242, 246))

    img.transpose(Image.FLIP_TOP_BOTTOM).save(out_path)


def generate_puck_top_texture(out_path: Path, digit: int | None, alpha: float = 1.0) -> None:
    """Uniform matte warm-stone ceramic puck top (RGB 172,168,160 + dark bevel) with right-side-up ID 1..8."""
    sz = 512
    bg = (172, 168, 160)
    img = Image.new("RGB", (sz, sz), bg)
    dr = ImageDraw.Draw(img)
    dr.ellipse([6, 6, sz - 6, sz - 6], outline=(86, 83, 78), width=16)
    if digit is not None and alpha > 0.01:
        try:
            font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 272)
        except Exception:
            font = ImageFont.load_default(size=272)
        ink = (14, 34, 118)
        col = tuple(int(round(bg[c] * (1.0 - alpha) + ink[c] * alpha)) for c in range(3))
        s = str(digit)
        bb = dr.textbbox((0, 0), s, font=font)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        dr.text(((sz - tw) // 2 - bb[0], (sz - th) // 2 - bb[1] - 18), s, fill=col, font=font)
        dr.rectangle([182, 386, 330, 412], fill=col)
    # Note: write_obj_puck_cap maps vt_y = 0.5 + 0.5*sin(ang) (+Y up), Mitsuba loads bitmap v=0 at bottom -> no flip!
    img.save(out_path)


class MirrorChamberV2Renderer:
    """Persistent Mitsuba 3 scene with fast in-place updates for all 4 articulating curved mirrors,
    the lowering L-hood (with top bowties + underside LED), and all 8 pucks."""

    def __init__(self, asset_dir: Path, spp: int = 16, hood_present: bool = True, digit_alpha: float = 0.0):
        self.asset_dir = asset_dir
        asset_dir.mkdir(parents=True, exist_ok=True)
        floor_tex = asset_dir / "terrazzo_floor.png"
        if not floor_tex.exists():
            generate_floor_texture(floor_tex)
        roof_tex = asset_dir / "roof_top.png"
        if not roof_tex.exists():
            generate_roof_top_texture(roof_tex)

        puck_side_obj = asset_dir / "puck_side.obj"
        puck_cap_obj = asset_dir / "puck_cap.obj"
        if not puck_side_obj.exists():
            write_obj_cylinder_side(puck_side_obj, PUCK_RADIUS, PUCK_HEIGHT, segs=36)
        if not puck_cap_obj.exists():
            write_obj_puck_cap(puck_cap_obj, PUCK_RADIUS, PUCK_HEIGHT, segs=36)

        scene_dict: dict = {
            "type": "scene",
            "integrator": {"type": "path", "max_depth": 8},
            "sensor": {
                "type": "perspective",
                "fov": FOV_X_DEG,
                "fov_axis": "x",
                "to_world": mi.ScalarTransform4f.look_at(CAM_POS.tolist(), CAM_TARGET.tolist(), CAM_UP.tolist()),
                "film": {"type": "hdrfilm", "width": WIDTH, "height": HEIGHT, "rfilter": {"type": "gaussian"}, "pixel_format": "rgb"},
                "sampler": {"type": "independent", "sample_count": spp},
            },
            "env_light": {"type": "constant", "radiance": {"type": "rgb", "value": [0.10, 0.105, 0.115]}},
            "key_light": {
                "type": "rectangle",
                "to_world": mi.ScalarTransform4f.translate([0.0, 12.0, 74.0]) @ mi.ScalarTransform4f.rotate([1,0,0], 180.0) @ mi.ScalarTransform4f.scale([34.0, 30.0, 1.0]),
                "emitter": {"type": "area", "radiance": {"type": "rgb", "value": [3.5, 3.45, 3.35]}},
            },
            "fill_light": {
                "type": "rectangle",
                "to_world": mi.ScalarTransform4f.translate([-40.0, -30.0, 50.0]) @ mi.ScalarTransform4f.look_at([0,0,0],[40,44,-38],[0,0,1]) @ mi.ScalarTransform4f.scale([20.0, 18.0, 1.0]),
                "emitter": {"type": "area", "radiance": {"type": "rgb", "value": [1.5, 1.6, 1.75]}},
            },
            "floor": {
                "type": "rectangle",
                "to_world": mi.ScalarTransform4f.translate([0.0, 12.5, 0.0]) @ mi.ScalarTransform4f.scale([45.0, 37.5, 1.0]),
                "bsdf": {"type": "diffuse", "reflectance": {"type": "bitmap", "filename": str(floor_tex), "filter_type": "bilinear"}},
            },
        }

        # Preload all 4 articulating convex cylindrical mirrors + curved backings individually!
        for m_name, p_bl, p_br, mh, base_tilt, m_rad in MIRROR_BASE_SPECS:
            verts, norms = curved_mirror_mesh_data(p_bl, p_br, mh, base_tilt, m_rad, segs=64)
            m_obj = asset_dir / f"{m_name}.obj"
            b_obj = asset_dir / f"{m_name}_back.obj"
            if not m_obj.exists():
                write_obj_curved_mirror(m_obj, verts, norms, segs=64)
            if not b_obj.exists():
                write_obj_curved_backing(b_obj, verts, norms, segs=64)
            scene_dict[m_name] = mi.load_dict({
                "type": "obj", "filename": str(m_obj),
                "bsdf": {"type": "conductor", "material": "none", "specular_reflectance": {"type": "rgb", "value": [0.87, 0.93, 0.90]}},
            })
            scene_dict[f"{m_name}_back"] = mi.load_dict({
                "type": "obj", "filename": str(b_obj),
                "bsdf": {"type": "diffuse", "reflectance": {"type": "rgb", "value": [0.045, 0.048, 0.055]}},
            })

        # 4 permanent vertical brass-banded calibration posts
        for pi, (px, py) in enumerate(POST_XY):
            for seg, (z0, z1, is_b) in enumerate([(0,4,False),(4,8,True),(8,12,False)]):
                col = [0.82, 0.70, 0.36] if is_b else [0.09, 0.10, 0.12]
                scene_dict[f"post_{pi}_{seg}"] = {
                    "type": "cylinder", "p0": [px, py, float(z0)], "p1": [px, py, float(z1)], "radius": 0.55,
                    "bsdf": {"type": "diffuse", "reflectance": {"type": "rgb", "value": col}},
                }
            scene_dict[f"post_{pi}_cap"] = {
                "type": "disk", "to_world": mi.ScalarTransform4f.translate([px, py, 12.0]) @ mi.ScalarTransform4f.scale(0.55),
                "bsdf": {"type": "diffuse", "reflectance": {"type": "rgb", "value": [0.82, 0.70, 0.36]}},
            }

        self.hood_present = hood_present
        if hood_present:
            shutter_obj = asset_dir / "shutter_wall.obj"
            roof_body_obj = asset_dir / "roof_body.obj"
            roof_top_obj = asset_dir / "roof_top.obj"
            led_obj = asset_dir / "hood_led.obj"
            if not shutter_obj.exists():
                write_obj_box(shutter_obj, -30.0, 30.0, 2.1, 2.9, 0.0, 18.2)
            if not roof_body_obj.exists():
                write_obj_box(roof_body_obj, ROOF_X_MIN, ROOF_X_MAX, 2.1, ROOF_Y_MAX, 17.5, 18.18)
            if not roof_top_obj.exists():
                write_obj_quad(roof_top_obj, np.array([
                    [ROOF_X_MIN, ROOF_Y_MIN, ROOF_Z_TOP],
                    [ROOF_X_MAX, ROOF_Y_MIN, ROOF_Z_TOP],
                    [ROOF_X_MAX, ROOF_Y_MAX, ROOF_Z_TOP],
                    [ROOF_X_MIN, ROOF_Y_MAX, ROOF_Z_TOP],
                ], dtype=np.float64))
            if not led_obj.exists():
                write_obj_quad(led_obj, np.array([
                    [-16.0, 21.0, 17.35], [16.0, 21.0, 17.35], [16.0, 5.5, 17.35], [-16.0, 5.5, 17.35],
                ], dtype=np.float64))
            hood_bsdf = {"type": "diffuse", "reflectance": {"type": "rgb", "value": [0.055, 0.058, 0.066]}}
            scene_dict["front_shutter"] = mi.load_dict({"type": "obj", "filename": str(shutter_obj), "bsdf": hood_bsdf})
            scene_dict["hood_roof"] = mi.load_dict({"type": "obj", "filename": str(roof_body_obj), "bsdf": hood_bsdf})
            scene_dict["roof_top"] = mi.load_dict({
                "type": "obj", "filename": str(roof_top_obj),
                "bsdf": {"type": "diffuse", "reflectance": {"type": "bitmap", "filename": str(roof_tex), "filter_type": "bilinear"}},
            })
            scene_dict["hood_led"] = mi.load_dict({
                "type": "obj", "filename": str(led_obj),
                "emitter": {"type": "area", "radiance": {"type": "rgb", "value": [2.4, 2.38, 2.30]}},
            })

        # 8 identical matte warm-stone ceramic pucks (dark charcoal cylindrical side + warm-stone top)
        for idx in range(1, NUM_PUCKS + 1):
            tex_p = asset_dir / f"puck_{idx}_a{int(round(digit_alpha * 100))}.png"
            if not tex_p.exists():
                generate_puck_top_texture(tex_p, idx if digit_alpha > 0.01 else None, alpha=digit_alpha)
            scene_dict[f"puck_{idx}_body"] = mi.load_dict({
                "type": "obj", "filename": str(puck_side_obj),
                "bsdf": {"type": "diffuse", "reflectance": {"type": "rgb", "value": [0.14, 0.14, 0.15]}},
            })
            scene_dict[f"puck_{idx}_top"] = mi.load_dict({
                "type": "obj", "filename": str(puck_cap_obj),
                "bsdf": {"type": "diffuse", "reflectance": {"type": "bitmap", "filename": str(tex_p), "filter_type": "bilinear"}},
            })

        self.scene = mi.load_dict(scene_dict)
        self.params = mi.traverse(self.scene)
        self.pos_key = "positions" if "puck_1_body.positions" in self.params else "vertex_positions"
        self.norm_key = "normals" if "M_L.normals" in self.params else "vertex_normals"
        self.is_flat = (self.pos_key == "vertex_positions")

        self.base_puck_body = {i: np.array(self.params[f"puck_{i}_body.{self.pos_key}"], dtype=np.float32).reshape(-1, 3).copy() for i in range(1, NUM_PUCKS + 1)}
        self.base_puck_top = {i: np.array(self.params[f"puck_{i}_top.{self.pos_key}"], dtype=np.float32).reshape(-1, 3).copy() for i in range(1, NUM_PUCKS + 1)}
        if hood_present:
            self.base_shutter = np.array(self.params[f"front_shutter.{self.pos_key}"], dtype=np.float32).reshape(-1, 3).copy()
            self.base_roof = np.array(self.params[f"hood_roof.{self.pos_key}"], dtype=np.float32).reshape(-1, 3).copy()
            self.base_rtop = np.array(self.params[f"roof_top.{self.pos_key}"], dtype=np.float32).reshape(-1, 3).copy()
            self.base_led = np.array(self.params[f"hood_led.{self.pos_key}"], dtype=np.float32).reshape(-1, 3).copy()

    def render_frame(self, puck_xy: np.ndarray, t_sec: float, hood_z_offset: float = 0.0, seed: int = 0) -> np.ndarray:
        # Update all 4 articulating convex cylindrical mirrors (both positions AND smooth vertex normals!)
        for mi_idx, (m_name, p_bl, p_br, mh, _, m_rad) in enumerate(MIRROR_BASE_SPECS):
            tilt = mirror_tilt_deg(mi_idx, t_sec)
            verts, norms = curved_mirror_mesh_data(p_bl, p_br, mh, tilt, m_rad, segs=64)
            bverts = curved_backing_verts(verts, norms, thick=1.4)
            v32, n32, b32 = verts.astype(np.float32), norms.astype(np.float32), bverts.astype(np.float32)
            self.params[f"{m_name}.{self.pos_key}"] = v32.ravel() if self.is_flat else v32
            self.params[f"{m_name}.{self.norm_key}"] = n32.ravel() if self.is_flat else n32
            self.params[f"{m_name}_back.{self.pos_key}"] = b32.ravel() if self.is_flat else b32

        for i in range(1, NUM_PUCKS + 1):
            dx, dy = float(puck_xy[i - 1, 0]), float(puck_xy[i - 1, 1])
            shift = np.array([dx, dy, 0.0], dtype=np.float32)
            b_arr = self.base_puck_body[i] + shift
            t_arr = self.base_puck_top[i] + shift
            self.params[f"puck_{i}_body.{self.pos_key}"] = b_arr.ravel() if self.is_flat else b_arr
            self.params[f"puck_{i}_top.{self.pos_key}"] = t_arr.ravel() if self.is_flat else t_arr

        if self.hood_present:
            zshift = np.array([0.0, 0.0, float(hood_z_offset)], dtype=np.float32)
            for name, base_v in [
                ("front_shutter", self.base_shutter),
                ("hood_roof", self.base_roof),
                ("roof_top", self.base_rtop),
                ("hood_led", self.base_led),
            ]:
                arr = base_v + zshift
                self.params[f"{name}.{self.pos_key}"] = arr.ravel() if self.is_flat else arr

        self.params.update()

        img_hdr = np.array(mi.render(self.scene, seed=seed), dtype=np.float32)
        dr.flush_malloc_cache()
        img_hdr = np.clip(img_hdr, 0.0, 6.0)
        img_tm = img_hdr / (1.0 + 0.35 * img_hdr)
        img_srgb = np.clip(img_tm, 0.0, 1.0) ** (1.0 / 2.2)
        img_u8 = np.clip(img_srgb * 255.0, 0, 255).astype(np.uint8)
        img_clean = cv2.bilateralFilter(img_u8, d=5, sigmaColor=14, sigmaSpace=2.5)
        rng = np.random.default_rng(10000 + seed)
        return np.clip(img_clean.astype(np.float32) + rng.normal(0.0, 0.65, img_clean.shape), 0, 255).astype(np.uint8)


def verify_observability(pos: np.ndarray) -> None:
    """Verify leaks=0 and zero_obs=0 across closed frames using exact curved raytracing."""
    shutter = PlanarRectVec(np.array([-30.0, 2.5, 0.0]), np.array([30.0, 2.5, 0.0]), 18.2)
    fwd = normalize(CAM_TARGET - CAM_POS)
    right = normalize(np.cross(fwd, CAM_UP))
    up = normalize(np.cross(right, fwd))
    fx = (WIDTH / 2.0) / math.tan(math.radians(FOV_X_DEG) / 2.0)
    R_cw = np.vstack([right, -up, fwd])
    us = np.arange(0, WIDTH, 3, dtype=np.float64)
    vs = np.arange(0, HEIGHT, 3, dtype=np.float64)
    uu, vv = np.meshgrid(us, vs)
    dirs0 = normalize(np.stack([(uu.ravel()-WIDTH/2)/fx, (vv.ravel()-HEIGHT/2)/fx, np.ones(uu.size)], axis=1) @ R_cw)

    leaks, zero_obs = 0, 0
    final_depths = [set() for _ in range(NUM_PUCKS)]
    d23_only_cnt = [0] * NUM_PUCKS
    sample_fis = list(range(54, N_FRAMES, 6)) + [N_FRAMES - 1]

    for fi in sample_fis:
        mirrors = build_analytic_mirrors(fi / FPS)
        orig = np.broadcast_to(CAM_POS, dirs0.shape).copy()
        dirs = dirs0.copy()
        active = np.ones(len(dirs), dtype=bool)
        last_m = np.full(len(dirs), -1, dtype=np.int32)
        puck_d = [[0, 0, 0, 0] for _ in range(NUM_PUCKS)]

        for depth in range(0, 4):
            idx = np.where(active)[0]
            if len(idx) == 0:
                break
            o, d, lm = orig[idx], dirs[idx], last_m[idx]
            best_t = np.full(len(idx), 1e12)
            best_kind = np.zeros(len(idx), dtype=np.int8)
            best_mi = np.full(len(idx), -1, dtype=np.int32)
            best_hit = np.zeros_like(o)
            best_n = np.zeros_like(o)
            for mi_i, m in enumerate(mirrors):
                ok, t, hit, n = m.intersect_vec(o, d, best_t, one_sided=True)
                ok &= (lm != mi_i)
                best_t = np.where(ok, t, best_t)
                best_kind = np.where(ok, 1, best_kind)
                best_mi = np.where(ok, mi_i, best_mi)
                best_hit = np.where(ok[:, None], hit, best_hit)
                best_n = np.where(ok[:, None], n, best_n)
            ok_s, ts = shutter.intersect_vec(o, d, best_t)
            best_t = np.where(ok_s, ts, best_t)
            best_kind = np.where(ok_s, 2, best_kind)
            ok_r = np.abs(d[:, 2]) > 1e-8
            tr = np.where(ok_r, (ROOF_Z_TOP - o[:, 2]) / np.where(ok_r, d[:, 2], 1.0), 1e12)
            pr = o + tr[:, None] * d
            ok_r &= (tr > 1e-2) & (tr < best_t) & (pr[:, 0] >= ROOF_X_MIN) & (pr[:, 0] <= ROOF_X_MAX) & (pr[:, 1] >= ROOF_Y_MIN) & (pr[:, 1] <= ROOF_Y_MAX)
            best_t = np.where(ok_r, tr, best_t)
            best_kind = np.where(ok_r, 2, best_kind)

            ok_p = d[:, 2] < -1e-5
            tp = np.where(ok_p, (PUCK_HEIGHT - o[:, 2]) / np.where(ok_p, d[:, 2], -1.0), 1e12)
            pp = o + tp[:, None] * d
            ok_p &= (tp > 1e-2) & (tp < best_t)
            if np.any(ok_p):
                pts = pp[ok_p, :2]
                for p in range(NUM_PUCKS):
                    c = int(np.sum(np.linalg.norm(pts - pos[fi, p], axis=1) <= PUCK_RADIUS))
                    puck_d[p][depth] += c
                    if depth == 0 and c > 0:
                        leaks += 1
            mr = best_kind == 1
            still = idx[mr]
            active[:] = False
            if len(still) > 0:
                active[still] = True
                hm, nm, dm = best_hit[mr], best_n[mr], d[mr]
                orig[still] = hm
                dirs[still] = normalize(dm - 2.0 * np.sum(dm * nm, axis=1, keepdims=True) * nm)
                last_m[still] = best_mi[mr]

        for p in range(NUM_PUCKS):
            if puck_d[p][1] + puck_d[p][2] + puck_d[p][3] == 0:
                zero_obs += 1
            if puck_d[p][1] == 0 and (puck_d[p][2] + puck_d[p][3]) > 0:
                d23_only_cnt[p] += 1
            if fi == N_FRAMES - 1:
                for dk in (1, 2, 3):
                    if puck_d[p][dk] >= 1:
                        final_depths[p].add(dk)

    assert leaks == 0 and zero_obs == 0, f"Observability failed: leaks={leaks}, zero_obs={zero_obs}"
    print(f"Verified 100% observability across {len(sample_fis)} closed frames (leaks=0, zero_obs=0).")
    print(f"  d23-only sample frames per puck: {d23_only_cnt}")
    print(f"  final rest visible depths: {[sorted(s) for s in final_depths]}")


def encode_mp4(frames_dir: Path, out_mp4: Path, fps: int = FPS) -> None:
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-framerate", str(fps),
        "-i", str(frames_dir / "frame_%04d.png"),
        "-an",
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-crf", "16",
        "-preset", "slow",
        "-movflags", "+faststart",
        "-map_metadata", "-1",
        "-fflags", "+bitexact",
        str(out_mp4),
    ]
    subprocess.run(cmd, check=True)


def run_preview(work_dir: Path) -> None:
    mi.set_variant("llvm_ad_rgb")
    ts, pos = generate_choreography()
    verify_observability(pos)
    work_dir.mkdir(parents=True, exist_ok=True)
    asset_dir = work_dir / "preview_assets"
    t0 = time.time()
    r_open = MirrorChamberV2Renderer(asset_dir, spp=24, hood_present=False, digit_alpha=1.0)
    im_open = r_open.render_frame(pos[0], t_sec=0.0, seed=1)
    Image.fromarray(im_open).save(work_dir / "preview_open.png")
    print(f"Open preview done in {time.time() - t0:.2f}s")

    t1 = time.time()
    r_closed = MirrorChamberV2Renderer(asset_dir, spp=20, hood_present=True, digit_alpha=0.0)
    im_mid = r_closed.render_frame(pos[156], t_sec=156 / FPS, hood_z_offset=0.0, seed=156)
    t2 = time.time()
    im_fin = r_closed.render_frame(pos[-1], t_sec=359 / FPS, hood_z_offset=0.0, seed=359)
    t3 = time.time()
    Image.fromarray(im_mid).save(work_dir / "preview_mid.png")
    Image.fromarray(im_fin).save(work_dir / "preview_final.png")
    print(f"Closed load+1st frame: {t2 - t1:.2f}s | In-place articulated 2nd frame: {t3 - t2:.2f}s")


def run_full(
    task_dir: Path,
    spp: int = 16,
    frames_dir_override: Path | None = None,
    start_frame: int = 0,
    end_frame: int = N_FRAMES,
    encode: bool = True,
) -> None:
    mi.set_variant("llvm_ad_rgb")
    ts, pos = generate_choreography()
    if start_frame == 0:
        verify_observability(pos)

    t_start_all = time.time()
    tmp_ctx = tempfile.TemporaryDirectory(prefix="vle_mirror_v2_") if frames_dir_override is None else None
    try:
        base_dir = Path(tmp_ctx.name) if tmp_ctx is not None else frames_dir_override
        assert base_dir is not None
        asset_dir = base_dir / "assets"
        frames_dir = base_dir / "frames"
        asset_dir.mkdir(parents=True, exist_ok=True)
        frames_dir.mkdir(parents=True, exist_ok=True)

        # Phase 1: frames 0..33 (stationary open calibration, static mirrors)
        need_p1 = [fi for fi in range(max(0, start_frame), min(34, end_frame)) if not (frames_dir / f"frame_{fi:04d}.png").exists()]
        if need_p1:
            r_open = MirrorChamberV2Renderer(asset_dir, spp=max(spp, 28), hood_present=False, digit_alpha=1.0)
            base_open = r_open.render_frame(pos[0], t_sec=0.0, seed=0)
            for fi in need_p1:
                rng = np.random.default_rng(5000 + fi)
                frame = np.clip(base_open.astype(np.float32) + rng.normal(0.0, 0.45, base_open.shape), 0, 255).astype(np.uint8)
                Image.fromarray(frame).save(frames_dir / f"frame_{fi:04d}.png")
            print(f"Phase 1 ({len(need_p1)} frames) complete ({time.time() - t_start_all:.1f}s)")

        # Phase 2: frames 34..53 (digit fade-out + L-hood lowering, mirrors still static)
        need_p2 = [fi for fi in range(max(34, start_frame), min(54, end_frame)) if not (frames_dir / f"frame_{fi:04d}.png").exists()]
        r_closed_shared = None
        if need_p2:
            for fi in need_p2:
                t = fi / FPS
                u_dig = np.clip((t - 1.40) / 0.45, 0.0, 1.0)
                alpha = float(1.0 - (u_dig * u_dig * (3.0 - 2.0 * u_dig)))
                if t < 1.50:
                    r_tr = MirrorChamberV2Renderer(asset_dir, spp=spp, hood_present=False, digit_alpha=alpha)
                    im = r_tr.render_frame(pos[fi], t_sec=t, seed=fi)
                else:
                    u_h = np.clip((t - 1.50) / 0.75, 0.0, 1.0)
                    s_h = u_h * u_h * (3.0 - 2.0 * u_h)
                    z_off = 44.0 * (1.0 - s_h)
                    if alpha <= 0.01:
                        if r_closed_shared is None:
                            r_closed_shared = MirrorChamberV2Renderer(asset_dir, spp=spp, hood_present=True, digit_alpha=0.0)
                        im = r_closed_shared.render_frame(pos[fi], t_sec=t, hood_z_offset=z_off, seed=fi)
                    else:
                        r_tr = MirrorChamberV2Renderer(asset_dir, spp=spp, hood_present=True, digit_alpha=alpha)
                        im = r_tr.render_frame(pos[fi], t_sec=t, hood_z_offset=z_off, seed=fi)
                Image.fromarray(im).save(frames_dir / f"frame_{fi:04d}.png")
            print(f"Phase 2 ({len(need_p2)} frames) complete ({time.time() - t_start_all:.1f}s)")

        # Phase 3: frames 54..335 (closed hood + all 4 curved mirrors continuously articulating!)
        need_p3 = [fi for fi in range(max(54, start_frame), min(336, end_frame)) if not (frames_dir / f"frame_{fi:04d}.png").exists()]
        if need_p3:
            r_closed = r_closed_shared if r_closed_shared is not None else MirrorChamberV2Renderer(asset_dir, spp=spp, hood_present=True, digit_alpha=0.0)
            for idx_k, fi in enumerate(need_p3):
                im = r_closed.render_frame(pos[fi], t_sec=fi / FPS, hood_z_offset=0.0, seed=fi)
                Image.fromarray(im).save(frames_dir / f"frame_{fi:04d}.png")
                if idx_k % 25 == 0 or idx_k == len(need_p3) - 1:
                    print(f"  Rendered frame {fi}/{N_FRAMES - 1} ({idx_k + 1}/{len(need_p3)} in chunk, {time.time() - t_start_all:.1f}s)")

        # Phase 4: frames 336..359 (stationary final rest behind closed hood)
        need_p4 = [fi for fi in range(max(336, start_frame), min(N_FRAMES, end_frame)) if not (frames_dir / f"frame_{fi:04d}.png").exists()]
        if need_p4:
            r_final = MirrorChamberV2Renderer(asset_dir, spp=max(spp, 28), hood_present=True, digit_alpha=0.0)
            base_final = r_final.render_frame(pos[-1], t_sec=336 / FPS, hood_z_offset=0.0, seed=336)
            for fi in need_p4:
                rng = np.random.default_rng(9000 + fi)
                frame = np.clip(base_final.astype(np.float32) + rng.normal(0.0, 0.45, base_final.shape), 0, 255).astype(np.uint8)
                Image.fromarray(frame).save(frames_dir / f"frame_{fi:04d}.png")
            print(f"Phase 4 ({len(need_p4)} frames) complete ({time.time() - t_start_all:.1f}s)")

        if encode:
            missing = [fi for fi in range(N_FRAMES) if not (frames_dir / f"frame_{fi:04d}.png").exists()]
            assert not missing, f"Cannot encode: missing {len(missing)} frames (first={missing[0]})"
            out_mp4 = task_dir / "environment" / "assets" / "mirror_chamber.mp4"
            encode_mp4(frames_dir, out_mp4, fps=FPS)
            mb = out_mp4.stat().st_size / (1024 * 1024)
            print(f"Encoded {out_mp4} ({mb:.2f} MiB) in {time.time() - t_start_all:.1f}s!")

            gt_dir = task_dir / "tests"
            gt_dir.mkdir(parents=True, exist_ok=True)
            gt_obj = {
                "tolerance_cm": 1.5,
                "pucks": {
                    str(i + 1): {
                        "x_cm": round(float(pos[-1, i, 0]), 3),
                        "y_cm": round(float(pos[-1, i, 1]), 3),
                    }
                    for i in range(NUM_PUCKS)
                },
            }
            (gt_dir / "gt.json").write_text(json.dumps(gt_obj, indent=2) + "\n", encoding="utf-8")
            print("Wrote tests/gt.json:", json.dumps(gt_obj))
    finally:
        if tmp_ctx is not None:
            tmp_ctx.cleanup()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--full", action="store_true")
    ap.add_argument("--spp", type=int, default=16)
    ap.add_argument("--frames-dir", type=Path, default=None)
    ap.add_argument("--start-frame", type=int, default=0)
    ap.add_argument("--end-frame", type=int, default=N_FRAMES)
    ap.add_argument("--no-encode", action="store_true")
    ap.add_argument("--task-dir", type=Path, default=Path(__file__).resolve().parent.parent)
    ap.add_argument("--preview-dir", type=Path, default=Path("/tmp/phys_mirror_v2_preview"))
    args = ap.parse_args()
    if args.preview:
        run_preview(args.preview_dir)
    elif args.full:
        run_full(
            args.task_dir,
            spp=args.spp,
            frames_dir_override=args.frames_dir,
            start_frame=args.start_frame,
            end_frame=args.end_frame,
            encode=not args.no_encode,
        )
    else:
        ap.error("Specify --preview or --full")


if __name__ == "__main__":
    main()
