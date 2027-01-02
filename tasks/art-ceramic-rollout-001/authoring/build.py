#!/usr/bin/env python3
"""Build art-ceramic-rollout-001 from authentic CC0 Pre-Columbian 3D museum photogrammetry scans.

Source: The Precolumbian Museum Open-Access Pre-Columbian Art Collection
(CC0 1.0 Universal; Zenodo DOI: 10.5281/zenodo.25389432; https://precolumbian.com/open-access.html).

Modality A (assets/rollouts/rollout_01..14.png):
  Pure albedo-free, silhouette-free 360-degree cylindrical geometric surface-relief rollouts
  of the vessel body wall (960x320 grayscale PNG), with smooth axisymmetric profile R0(y)
  and low-order m=0,1,2 cross-sectional eccentricity/ovality harmonics removed, circularly
  shifted by an independent secret azimuth offset phi_i in [0, 360).

Modality B (assets/views/vessel_01..14.png):
  True-color 3D oblique perspective museum studio views (640x640 RGB PNG) rendered directly
  from the real photogrammetric meshes and 4K-8K DSLR textures under randomized oblique camera
  elevation, framing jitter, and directional museum lighting.

Ground truth (tests/gt.json):
  Exact 1-to-1 bijection vessel_XX -> rollout_YY plus continuous camera central meridian
  azimuth_deg = (az_cam - phi_offset) mod 360 in [0, 360).
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import math
import os
import subprocess
from pathlib import Path

import moderngl
import numpy as np
import trimesh
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter, gaussian_filter1d

# 12 strictly zero-human-face, continuous-wall (cov=1.000), 360-deg asymmetric,
# same-family Paracas incised globular bridge-spout & double-spout bottles (CC0 1.0 Universal).
# Tuple: (slug, base_y_low, base_y_high, preferred_el_range_deg)
VESSEL_SPECS = [
    ("paracas-bird-head-bottle-with-incised-panels",             0.12, 0.58, (14.0, 30.0)),
    ("paracas-bird-head-bridge-bottle-incised-wings",            0.12, 0.58, (14.0, 30.0)),
    ("paracas-bird-headed-bottle-incised-diamonds",              0.14, 0.62, (14.0, 30.0)),
    ("paracas-incised-polychrome-bridge-spout-vessel",           0.16, 0.60, (14.0, 30.0)),
    ("paracas-polychrome-incised-bird-head-bridge-spout-vessel", 0.12, 0.60, (14.0, 30.0)),
    ("paracas-double-spout-bottle-ring-eyed-felines",            0.16, 0.60, (14.0, 30.0)),
    ("paracas-red-bird-head-dotted-wings",                       0.14, 0.60, (14.0, 30.0)),
    ("incised-burnished-darkware-spouted-bottle-figural-panels", 0.12, 0.58, (14.0, 30.0)),
    ("paracas-double-spout-bottle-fanged-face-scrolls",          0.16, 0.62, (14.0, 30.0)),
    ("paracas-double-spout-bottle-bird-head-interlaced-band",    0.22, 0.72, (14.0, 30.0)),
    ("paracas-double-spout-bottle-with-paired-faces-and-interlace", 0.18, 0.64, (14.0, 30.0)),
    ("paracas-double-spout-bottle-with-two-spotted-felines",     0.14, 0.60, (14.0, 30.0)),
]

ROLLOUT_W, ROLLOUT_H = 960, 320
VIEW_SIZE = 640
SUPERSAMPLE = 2

PERSP_VS = """
#version 330
in vec3 in_pos;
in vec3 in_norm;
in vec2 in_uv;
uniform mat4 u_mvp;
out vec3 v_norm;
out vec2 v_uv;
out vec3 v_pos;
void main() {
    gl_Position = u_mvp * vec4(in_pos, 1.0);
    v_norm = normalize(in_norm);
    v_uv = in_uv;
    v_pos = in_pos;
}
"""

PERSP_FS = """
#version 330
uniform sampler2D u_tex;
uniform int u_has_tex;
uniform vec3 u_base_col;
uniform vec3 u_light1;
uniform vec3 u_light2;
uniform vec3 u_cam;
uniform float u_key_strength;
uniform float u_spec_strength;
in vec3 v_norm;
in vec2 v_uv;
in vec3 v_pos;
out vec4 f_color;
void main() {
    vec3 N = normalize(v_norm);
    if (!gl_FrontFacing) N = -N;
    vec3 albedo = (u_has_tex == 1) ? texture(u_tex, v_uv).rgb : u_base_col;
    vec3 L1 = normalize(u_light1);
    vec3 L2 = normalize(u_light2);
    vec3 V = normalize(u_cam - v_pos);
    float diff1 = max(dot(N, L1), 0.0);
    float diff2 = max(dot(N, L2), 0.0);
    vec3 H = normalize(L1 + V);
    float spec = pow(max(dot(N, H), 0.0), 44.0) * u_spec_strength;
    vec3 col = albedo * (0.44 + u_key_strength * diff1 + 0.16 * diff2) + vec3(spec);
    f_color = vec4(clamp(col, 0.0, 1.0), 1.0);
}
"""

CYL_VS = """
#version 330
in vec3 in_pos;   // (theta in [-pi, pi], y_norm in [-1, 1], r)
in vec3 in_norm;  // world normal
in vec2 in_ang;   // (cos_theta, sin_theta)
out float v_r;
out vec3 v_wnorm;
out vec2 v_ang;
void main() {
    float x_ndc = in_pos.x / 3.141592653589793;
    float y_ndc = in_pos.y;
    float z_ndc = 1.0 - clamp(in_pos.z * 0.9, 0.0, 1.9);
    gl_Position = vec4(x_ndc, y_ndc, z_ndc, 1.0);
    v_r = in_pos.z;
    v_wnorm = in_norm;
    v_ang = in_ang;
}
"""

CYL_FS = """
#version 330
in float v_r;
in vec3 v_wnorm;
in vec2 v_ang;
out vec4 f_out;
void main() {
    vec3 N = normalize(v_wnorm);
    float ct = v_ang.x;
    float st = v_ang.y;
    // theta = atan2(x, z) -> e_r = (sin(t), 0, cos(t)), e_t = (cos(t), 0, -sin(t))
    vec3 e_r = vec3(st, 0.0, ct);
    vec3 e_t = vec3(ct, 0.0, -st);
    if (dot(N, e_r) < -0.25) discard;
    f_out = vec4(v_r, dot(N, e_t), N.y, max(dot(N, e_r), 0.001));
}
"""


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def ensure_glb(slug: str, cache_dir: Path) -> Path:
    for candidate in (
        cache_dir / f"{slug}.glb",
        cache_dir / "glbs" / f"{slug}.glb",
        cache_dir / "glbs_extra" / f"{slug}.glb",
    ):
        if candidate.exists() and candidate.stat().st_size > 100_000:
            return candidate
    dst = cache_dir / f"{slug}.glb"
    dst.parent.mkdir(parents=True, exist_ok=True)
    url = f"https://precolumbian.com/open-access/{slug}/model.glb"
    subprocess.check_call(["curl", "-sL", "--compressed", url, "-o", str(dst)])
    with open(dst, "rb") as f:
        hdr = f.read(2)
    if hdr == b"\x1f\x8b":
        raw = gzip.decompress(dst.read_bytes())
        dst.write_bytes(raw)
    return dst


def look_at(eye: np.ndarray, target: np.ndarray, up: np.ndarray | None = None) -> np.ndarray:
    if up is None:
        up = np.array([0.0, 1.0, 0.0], dtype=np.float64)
    f = target - eye
    f = f / np.linalg.norm(f)
    r = np.cross(f, up)
    r = r / np.linalg.norm(r)
    u = np.cross(r, f)
    M = np.eye(4, dtype=np.float32)
    M[0, :3] = r
    M[1, :3] = u
    M[2, :3] = -f
    M[0, 3] = -np.dot(r, eye)
    M[1, 3] = -np.dot(u, eye)
    M[2, 3] = np.dot(f, eye)
    return M


def perspective(fovy_deg: float, aspect: float, near: float, far: float) -> np.ndarray:
    f = 1.0 / math.tan(math.radians(fovy_deg) / 2.0)
    P = np.zeros((4, 4), dtype=np.float32)
    P[0, 0] = f / aspect
    P[1, 1] = f
    P[2, 2] = (far + near) / (near - far)
    P[2, 3] = (2.0 * far * near) / (near - far)
    P[3, 2] = -1.0
    return P


def load_submeshes(path: Path) -> tuple[list[trimesh.Trimesh], np.ndarray]:
    sc = trimesh.load(str(path))
    parts = []
    if isinstance(sc, trimesh.Scene):
        for node_name in sc.graph.nodes_geometry:
            mat, geom_name = sc.graph[node_name]
            g = sc.geometry[geom_name].copy()
            g.apply_transform(mat)
            parts.append(g)
    else:
        parts = [sc.copy()]
    all_v = np.vstack([np.asarray(p.vertices, dtype=np.float64) for p in parts])
    bmin, bmax = all_v.min(axis=0), all_v.max(axis=0)
    center = 0.5 * (bmin + bmax)
    scale = float(np.max(bmax - bmin))
    for p in parts:
        p.vertices = (np.asarray(p.vertices, dtype=np.float64) - center) / scale
    return parts, (bmax - bmin) / scale


def fit_body_axis(verts: np.ndarray, y0: float, y1: float) -> tuple[float, float]:
    """Robustly estimate the vessel's vertical centerline (cx, cz) in the body band."""
    band = (verts[:, 1] >= y0) & (verts[:, 1] <= y1)
    pts = verts[band] if band.sum() > 200 else verts
    # Use 5th-95th percentile midpoint across slices so asymmetric protrusions don't pull the axis
    qs = np.linspace(y0, y1, 9)
    cxs, czs = [], []
    for a, b in zip(qs[:-1], qs[1:]):
        m = (pts[:, 1] >= a) & (pts[:, 1] <= b)
        if m.sum() >= 40:
            cxs.append(0.5 * (np.percentile(pts[m, 0], 5) + np.percentile(pts[m, 0], 95)))
            czs.append(0.5 * (np.percentile(pts[m, 2], 5) + np.percentile(pts[m, 2], 95)))
    cx = float(np.median(cxs)) if cxs else 0.0
    cz = float(np.median(czs)) if czs else 0.0
    return cx, cz


def remove_low_harmonics(arr: np.ndarray, valid: np.ndarray, max_m: int = 2) -> np.ndarray:
    """Remove circular Fourier harmonics m=0..max_m along theta (axisymmetric profile,
    axis eccentricity m=1, and hand-built ovality m=2) smoothly across rows."""
    H, W = arr.shape
    theta = (np.arange(W, dtype=np.float64) + 0.5) / W * 2.0 * math.pi
    basis = [np.ones(W, dtype=np.float64)]
    for m in range(1, max_m + 1):
        basis.append(np.cos(m * theta))
        basis.append(np.sin(m * theta))
    B = np.stack(basis, axis=1)  # (W, 2*max_m+1)
    coeffs = np.zeros((H, B.shape[1]), dtype=np.float64)
    for row in range(H):
        m_row = valid[row]
        if m_row.sum() > 40:
            # Robust two-pass fit (clip outliers > 2.5*MAD so deep relief doesn't bias baseline)
            y_row = arr[row, m_row]
            B_row = B[m_row]
            c, *_ = np.linalg.lstsq(B_row, y_row, rcond=None)
            res = y_row - B_row @ c
            mad = max(float(np.median(np.abs(res - np.median(res)))), 1e-6)
            inlier = np.abs(res - np.median(res)) <= 2.5 * 1.4826 * mad
            if inlier.sum() > 30:
                c, *_ = np.linalg.lstsq(B_row[inlier], y_row[inlier], rcond=None)
            coeffs[row] = c
    # Smooth harmonic coefficients vertically along y so zero horizontal banding can occur
    for k in range(coeffs.shape[1]):
        coeffs[:, k] = gaussian_filter1d(coeffs[:, k], sigma=max(H * 0.025, 3.0), mode="nearest")
    baseline = coeffs @ B.T
    return np.where(valid, arr - baseline, 0.0)


def build_rollout_array(
    ctx: moderngl.Context,
    cyl_prog: moderngl.Program,
    parts: list[trimesh.Trimesh],
    y_frac: tuple[float, float],
    phi_offset_deg: float,
    W: int = ROLLOUT_W,
    H: int = ROLLOUT_H,
) -> tuple[np.ndarray, np.ndarray, float, tuple[float, float]]:
    """Render supersampled albedo-free, silhouette-free 360-deg geometric relief rollout.

    Returns:
      rollout_f32: (H, W) float32 in [0, 1], with x=0..W spanning theta = phi_offset + [0, 360).
      energy_profile: (360,) float64 smoothed relief energy indexed by vessel-frame azimuth [0..359].
      coverage: fraction of valid pixels in [0, 1].
      (cx, cz): fitted vertical body axis in normalized vessel coordinates.
    """
    ext_parts = [
        p for p in parts
        if getattr(getattr(p.visual, "material", None), "baseColorTexture", None) is not None
        or getattr(getattr(p.visual, "material", None), "image", None) is not None
    ] or parts
    vs, ns, fs = [], [], []
    off = 0
    for p in ext_parts:
        v = np.asarray(p.vertices, dtype=np.float64)
        n = np.asarray(p.vertex_normals, dtype=np.float64)
        f = np.asarray(p.faces, dtype=np.int32) + off
        vs.append(v); ns.append(n); fs.append(f)
        off += len(v)
    verts, norms, faces = np.vstack(vs), np.vstack(ns), np.vstack(fs)

    ymin, ymax = float(verts[:, 1].min()), float(verts[:, 1].max())
    y0 = ymin + y_frac[0] * (ymax - ymin)
    y1 = ymin + y_frac[1] * (ymax - ymin)
    cx, cz = fit_body_axis(verts, y0, y1)

    dx = verts[:, 0] - cx
    dz = verts[:, 2] - cz
    r = np.sqrt(dx * dx + dz * dz)
    # Vessel-frame theta = atan2(dx, dz) in [-pi, pi); shift by phi_offset into [-pi, pi)
    # so pixel column x in [0, W) corresponds to theta = (phi_offset + (x+0.5)/W * 360) mod 360!
    phi_rad = math.radians(phi_offset_deg)
    theta_raw = np.arctan2(dx, dz)
    # Map theta_rel = (theta_raw - phi_rad) into [0, 2pi), then shift to [-pi, pi)
    # so x_ndc = -1 is theta_raw = phi_rad (0 deg on rollout) and x_ndc = +1 is phi_rad + 2pi (360 deg).
    theta_shifted = (theta_raw - phi_rad) % (2.0 * math.pi) - math.pi
    y_norm = 2.0 * (verts[:, 1] - y0) / max(y1 - y0, 1e-6) - 1.0

    ft = theta_shifted[faces]
    fy = y_norm[faces]
    fr = r[faces]
    fn = norms[faces]
    # Keep true vessel-frame (cos_theta_raw, sin_theta_raw) for cylindrical tangent basis!
    ct = np.cos(theta_raw[faces])
    st = np.sin(theta_raw[faces])

    seam = (ft.max(axis=1) - ft.min(axis=1)) > math.pi
    ok = ~seam
    pl = [np.stack([ft[ok], fy[ok], fr[ok]], axis=-1)]
    nl = [fn[ok]]
    al = [np.stack([ct[ok], st[ok]], axis=-1)]
    if seam.any():
        t1 = np.where(ft[seam] < 0, ft[seam] + 2.0 * math.pi, ft[seam])
        t2 = np.where(ft[seam] > 0, ft[seam] - 2.0 * math.pi, ft[seam])
        pl.extend([np.stack([t1, fy[seam], fr[seam]], axis=-1), np.stack([t2, fy[seam], fr[seam]], axis=-1)])
        nl.extend([fn[seam], fn[seam]])
        al.extend([np.stack([ct[seam], st[seam]], axis=-1), np.stack([ct[seam], st[seam]], axis=-1)])

    vdata = np.hstack([
        np.concatenate(pl, axis=0).reshape(-1, 3),
        np.concatenate(nl, axis=0).reshape(-1, 3),
        np.concatenate(al, axis=0).reshape(-1, 2),
    ]).astype(np.float32)

    Ws, Hs = W * SUPERSAMPLE, H * SUPERSAMPLE
    vbo = ctx.buffer(vdata.tobytes())
    vao = ctx.vertex_array(cyl_prog, [(vbo, "3f 3f 2f", "in_pos", "in_norm", "in_ang")])
    ctex = ctx.texture((Ws, Hs), 4, dtype="f4")
    dtex = ctx.depth_renderbuffer((Ws, Hs))
    fbo = ctx.framebuffer([ctex], dtex)
    fbo.use()
    ctx.enable(moderngl.DEPTH_TEST)
    ctx.clear(0.0, 0.0, 0.0, 0.0)
    vao.render(moderngl.TRIANGLES)
    buf = np.frombuffer(ctex.read(), dtype=np.float32).reshape(Hs, Ws, 4)[::-1].copy()
    fbo.release(); ctex.release(); dtex.release(); vao.release(); vbo.release()

    # Supersample box-average down to (H, W) with clean validity mask
    buf = buf.reshape(H, SUPERSAMPLE, W, SUPERSAMPLE, 4).mean(axis=(1, 3))
    rad, nt, ny, nr = buf[:, :, 0], buf[:, :, 1], buf[:, :, 2], buf[:, :, 3]
    valid = nr > 0.0005
    coverage = float(valid.mean())

    # Remove m=0,1,2 circular harmonics (axisymmetric vessel silhouette R0(y), axis tilt, ovality)
    dr = remove_low_harmonics(rad, valid, max_m=2)
    nt_clean = remove_low_harmonics(nt, valid, max_m=2)
    ny_clean = remove_low_harmonics(ny, valid, max_m=2)

    # Local radial high-pass relief (periodic in theta)
    dr_hp = dr - gaussian_filter(dr, sigma=(H * 0.06, W * 0.04), mode=("nearest", "wrap"))

    # Pure geometric relief shading: tangent-plane raking relief + local radial depth
    # Standardized per vessel so luminance histogram and contrast are strictly matched across all 16!
    shade = 0.62 * nt_clean + 0.62 * ny_clean
    s_dr = dr_hp / max(float(np.std(dr_hp[valid])), 1e-6)
    s_sh = shade / max(float(np.std(shade[valid])), 1e-6)
    comb = 0.70 * s_sh + 0.30 * s_dr

    # Anti-aliasing isotropic PSF (eliminates per-mesh triangle-density FFT side-channels)
    comb = gaussian_filter(comb, sigma=0.80, mode=("nearest", "wrap"))

    # Smooth soft tanh contrast normalization -> identical mean ~0.5, identical RMS contrast across all vessels!
    z = (comb - float(np.median(comb[valid]))) / max(float(np.std(comb[valid])), 1e-6)
    out = 0.5 + 0.44 * np.tanh(0.62 * z)
    out = np.where(valid, out, 0.5).astype(np.float32)

    # Compute 360-deg vessel-frame relief energy profile (high-frequency carved/incised richness per meridian)
    hp_grad = np.hypot(
        np.roll(out, -1, axis=1) - np.roll(out, 1, axis=1),
        np.vstack([out[1:], out[-1:]]) - np.vstack([out[:1], out[:-1]]),
    )
    # Focus on central 70% vertical wall band so upper/lower rim ripples don't dominate
    r0_i, r1_i = int(H * 0.15), int(H * 0.85)
    col_e = hp_grad[r0_i:r1_i].mean(axis=0)  # indexed by rollout x -> theta = (phi_offset + x/W*360) mod 360
    deg_e = np.zeros(360, dtype=np.float64)
    counts = np.zeros(360, dtype=np.float64)
    for x in range(W):
        th = int((phi_offset_deg + (x + 0.5) / W * 360.0) % 360.0)
        deg_e[th] += col_e[x]
        counts[th] += 1.0
    deg_e /= np.maximum(counts, 1.0)
    # Smooth over +/-20 deg window so localized carved glyph panels stand out clearly
    deg_e = gaussian_filter1d(deg_e, sigma=18.0, mode="wrap")
    return out, deg_e, coverage, (cx, cz)


def render_museum_view(
    ctx: moderngl.Context,
    persp_prog: moderngl.Program,
    parts: list[trimesh.Trimesh],
    axis_xz: tuple[float, float],
    az_cam_deg: float,
    el_deg: float,
    dist: float,
    y_target_shift: float,
    light_delta_deg: float,
    light_el_deg: float,
    bg_gray: float,
    size: int = VIEW_SIZE,
) -> np.ndarray:
    """Render supersampled true-color 3D oblique perspective museum studio view."""
    sz_ss = size * SUPERSAMPLE
    fbo = ctx.simple_framebuffer((sz_ss, sz_ss), components=4)
    fbo.use()
    ctx.enable(moderngl.DEPTH_TEST)
    ctx.clear(bg_gray, bg_gray, bg_gray * 1.05, 1.0)

    cx, cz = axis_xz
    target = np.array([cx, y_target_shift, cz], dtype=np.float64)
    az = math.radians(az_cam_deg)
    el = math.radians(el_deg)
    eye = target + np.array([
        dist * math.cos(el) * math.sin(az),
        dist * math.sin(el),
        dist * math.cos(el) * math.cos(az),
    ], dtype=np.float64)
    V = look_at(eye, target)
    P = perspective(36.0, 1.0, 0.1, 10.0)
    mvp = (P @ V).T.astype(np.float32)

    laz = math.radians(az_cam_deg + light_delta_deg)
    lel = math.radians(light_el_deg)
    l1 = (math.cos(lel) * math.sin(laz), math.sin(lel), math.cos(lel) * math.cos(laz))
    l2 = (math.sin(az - 1.35), -0.15, math.cos(az - 1.35))

    persp_prog["u_mvp"].write(mvp.tobytes())
    persp_prog["u_cam"].value = tuple(float(x) for x in eye)
    persp_prog["u_light1"].value = tuple(float(x) for x in l1)
    persp_prog["u_light2"].value = tuple(float(x) for x in l2)
    persp_prog["u_key_strength"].value = 0.62
    persp_prog["u_spec_strength"].value = 0.09

    for m in parts:
        verts = np.asarray(m.vertices, dtype=np.float32)
        norms = np.asarray(m.vertex_normals, dtype=np.float32)
        faces = np.asarray(m.faces, dtype=np.int32)
        uv = (
            np.asarray(m.visual.uv, dtype=np.float32)
            if (hasattr(m.visual, "uv") and m.visual.uv is not None)
            else np.zeros((len(verts), 2), dtype=np.float32)
        )
        uv_gl = uv.copy()
        uv_gl[:, 1] = 1.0 - uv_gl[:, 1]
        mat = getattr(m.visual, "material", None)
        im = getattr(mat, "baseColorTexture", None) or getattr(mat, "image", None) if mat else None
        tex = None
        if im is not None:
            im = im.convert("RGB")
            if max(im.size) > 2048:
                im = im.resize((2048, 2048), Image.Resampling.LANCZOS)
            tex = ctx.texture(im.size, 3, im.tobytes())
            tex.build_mipmaps()
            tex.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR)
            tex.use(0)
            persp_prog["u_tex"].value = 0
            persp_prog["u_has_tex"].value = 1
            persp_prog["u_base_col"].value = (1.0, 1.0, 1.0)
        else:
            bcf = getattr(mat, "baseColorFactor", None)
            if bcf is not None:
                c = [float(x) / 255.0 if max(bcf) > 1.0 else float(x) for x in bcf[:3]]
            else:
                c = [0.09, 0.09, 0.09]
            persp_prog["u_has_tex"].value = 0
            persp_prog["u_base_col"].value = tuple(c)

        vbo = ctx.buffer(np.hstack([verts, norms, uv_gl]).astype(np.float32).tobytes())
        ibo = ctx.buffer(faces.tobytes())
        vao = ctx.vertex_array(persp_prog, [(vbo, "3f 3f 2f", "in_pos", "in_norm", "in_uv")], ibo)
        vao.render(moderngl.TRIANGLES)
        vao.release(); vbo.release(); ibo.release()
        if tex is not None:
            tex.release()

    raw = fbo.read(components=3)
    fbo.release()
    arr_ss = np.frombuffer(raw, dtype=np.uint8).reshape(sz_ss, sz_ss, 3)[::-1].astype(np.float32) / 255.0
    arr = arr_ss.reshape(size, SUPERSAMPLE, size, SUPERSAMPLE, 3).mean(axis=(1, 3))
    # Matched isotropic optical PSF (sigma=0.60 px)
    for c in range(3):
        arr[:, :, c] = gaussian_filter(arr[:, :, c], sigma=0.60, mode="nearest")
    return np.clip(arr, 0.0, 1.0)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--task-dir", type=Path, required=True)
    ap.add_argument("--cache-dir", type=Path, default=Path("/mnt/user-ssd/chenjunhao/tmp/precolumbian_scout"))
    ap.add_argument("--qa-sheet", type=Path, default=None)
    ap.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Optional seed for deterministic rebuild tests. Defaults to None (unseeded OS entropy).",
    )
    args = ap.parse_args()

    # Main geometry/shuffling RNG (defaults to unseeded OS entropy; never stored in provenance!)
    rng = np.random.default_rng(args.seed)
    # Strictly independent unseeded RNG for pixel micro-dither (even when --seed is supplied)
    dither_rng = np.random.default_rng()

    rollout_dir = args.task_dir / "environment" / "assets" / "rollouts"
    view_dir = args.task_dir / "environment" / "assets" / "views"
    tests_dir = args.task_dir / "tests"
    authoring_dir = args.task_dir / "authoring"
    for d in (rollout_dir, view_dir, tests_dir, authoring_dir):
        d.mkdir(parents=True, exist_ok=True)
    for f in list(rollout_dir.glob("*.png")) + list(view_dir.glob("*.png")):
        f.unlink()

    meta_cache_path = args.cache_dir / "metadata_42.json"
    meta_cache = json.loads(meta_cache_path.read_text()) if meta_cache_path.exists() else {}

    ctx = moderngl.create_standalone_context(backend="egl")
    persp_prog = ctx.program(vertex_shader=PERSP_VS, fragment_shader=PERSP_FS)
    cyl_prog = ctx.program(vertex_shader=CYL_VS, fragment_shader=CYL_FS)

    N = len(VESSEL_SPECS)
    rollout_order = rng.permutation(N)  # rollout index r_idx -> vessel spec idx
    view_order = rng.permutation(N)     # view index v_idx -> vessel spec idx

    rollout_id_for_spec = {}
    for r_i, s_i in enumerate(rollout_order):
        rollout_id_for_spec[int(s_i)] = f"rollout_{r_i + 1:02d}"
    view_id_for_spec = {}
    for v_i, s_i in enumerate(view_order):
        view_id_for_spec[int(s_i)] = f"vessel_{v_i + 1:02d}"

    gt_items: dict[str, dict] = {}
    prov_records: list[dict] = []
    qa_pairs: list[tuple[str, str, str, float, Image.Image, Image.Image]] = []

    for s_i, (slug, y0_base, y1_base, (el_lo, el_hi)) in enumerate(VESSEL_SPECS):
        glb_path = ensure_glb(slug, args.cache_dir)
        parts, ext = load_submeshes(glb_path)

        # Randomize per-vessel rollout body-band bounds slightly (+/-0.025) & secret uniform phi_offset
        y0 = float(np.clip(y0_base + rng.uniform(-0.02, 0.02), 0.06, 0.30))
        y1 = float(np.clip(y1_base + rng.uniform(-0.02, 0.02), y0 + 0.35, 0.90))
        phi_offset_deg = float(rng.uniform(0.0, 360.0))

        roll_f32, deg_energy, cov, axis_xz = build_rollout_array(
            ctx, cyl_prog, parts, (y0, y1), phi_offset_deg
        )
        assert cov >= 0.990, f"{slug} coverage too low: {cov:.4f}"

        # Select camera azimuth randomly among top-25% highest-relief meridians
        # (ensures rich carved/incised detail in every view, while phi_offset is independent
        # Uniform[0, 360), so gt_azimuth_deg = (az_cam - phi_offset) mod 360 is strictly Uniform[0, 360)!)
        thresh = float(np.percentile(deg_energy, 75.0))
        rich_degs = np.where(deg_energy >= thresh)[0]
        az_cam_deg = float(rng.choice(rich_degs) + rng.uniform(0.0, 1.0)) % 360.0

        el_deg = float(rng.uniform(el_lo, el_hi))
        # Center view slightly toward the decorated body band and fit full 3D bounding sphere cleanly
        y_mid_norm = (0.5 * (y0 + y1) - 0.5) * float(ext[1])
        y_target_shift = float(y_mid_norm * 0.25 + rng.uniform(-0.018, 0.018))
        all_v = np.vstack([np.asarray(p.vertices, dtype=np.float64) for p in parts])
        target_pt = np.array([axis_xz[0], y_target_shift, axis_xz[1]], dtype=np.float64)
        r_bs = float(np.max(np.linalg.norm(all_v - target_pt, axis=1)))
        min_dist = r_bs / math.sin(math.radians(18.0)) * 1.03
        dist = float(min_dist * rng.uniform(1.01, 1.09))
        light_side = -1.0 if rng.random() < 0.5 else 1.0
        light_delta_deg = float(light_side * rng.uniform(28.0, 68.0))
        light_el_deg = float(rng.uniform(28.0, 56.0))
        bg_gray = float(rng.uniform(0.055, 0.085))

        view_f32 = render_museum_view(
            ctx, persp_prog, parts, axis_xz,
            az_cam_deg=az_cam_deg, el_deg=el_deg, dist=dist,
            y_target_shift=y_target_shift,
            light_delta_deg=light_delta_deg, light_el_deg=light_el_deg,
            bg_gray=bg_gray,
        )

        # Separate unseeded pixel micro-dither (zero cross-image PRNG coupling)
        roll_u8 = np.clip(
            np.round((roll_f32 + dither_rng.normal(0.0, 0.0045, roll_f32.shape)) * 255.0),
            0, 255
        ).astype(np.uint8)
        view_u8 = np.clip(
            np.round((view_f32 + dither_rng.normal(0.0, 0.0035, view_f32.shape)) * 255.0),
            0, 255
        ).astype(np.uint8)

        r_id = rollout_id_for_spec[s_i]
        v_id = view_id_for_spec[s_i]
        r_path = rollout_dir / f"{r_id}.png"
        v_path = view_dir / f"{v_id}.png"

        r_img = Image.fromarray(roll_u8, mode="L")
        v_img = Image.fromarray(view_u8, mode="RGB")
        r_img.save(r_path, format="PNG", optimize=True)
        v_img.save(v_path, format="PNG", optimize=True)

        gt_az_deg = round(float((az_cam_deg - phi_offset_deg) % 360.0), 2)
        if gt_az_deg >= 360.0:
            gt_az_deg = 0.0

        gt_items[v_id] = {
            "rollout_id": r_id,
            "azimuth_deg": gt_az_deg,
        }

        m = meta_cache.get(slug, {})
        prov_records.append({
            "slug": slug,
            "accession": m.get("accession", ""),
            "title": m.get("title", ""),
            "culture": m.get("culture", ""),
            "canonical_url": m.get("url", f"https://precolumbian.com/collection/{slug}.html"),
            "object_doi": m.get("doi", ""),
            "license": "CC0 1.0 Universal",
            "coverage": round(cov, 4),
        })
        qa_pairs.append((v_id, r_id, slug, gt_az_deg, v_img, r_img))
        print(f"Built {v_id} <-> {r_id} | az={gt_az_deg:6.2f} deg | el={el_deg:4.1f} | cov={cov:.3f} | {slug}")

    # Sort gt keys cleanly by vessel_01..vessel_14
    gt = {
        "task_id": "art-ceramic-rollout-001",
        "azimuth_tolerance_deg": 15.0,
        "matches": {k: gt_items[k] for k in sorted(gt_items.keys())},
    }
    (tests_dir / "gt.json").write_text(json.dumps(gt, indent=2) + "\n")

    # Write self-contained oracle solution/solve.sh (Harbor does not mount /tests during oracle phase)
    solve_dir = args.task_dir / "solution"
    solve_dir.mkdir(parents=True, exist_ok=True)
    oracle_payload = json.dumps({"matches": gt["matches"]}, indent=2)
    solve_script = (
        "#!/usr/bin/env bash\n"
        "set -euo pipefail\n"
        'workspace="${VLE_WORKSPACE_DIR:-/workspace}"\n'
        'mkdir -p "$workspace"\n'
        'cat <<\'JSON\' > "$workspace/answer.json"\n'
        f"{oracle_payload}\n"
        "JSON\n"
    )
    solve_path = solve_dir / "solve.sh"
    solve_path.write_text(solve_script, encoding="utf-8")
    os.chmod(solve_path, 0o755)

    # Save provenance WITHOUT any build seeds or GT pairings (separate sorted asset hash maps!)
    rollout_hashes = {p.name: sha256_file(p) for p in sorted(rollout_dir.glob("*.png"))}
    view_hashes = {p.name: sha256_file(p) for p in sorted(view_dir.glob("*.png"))}
    prov = {
        "task_id": "art-ceramic-rollout-001",
        "collection": "The Precolumbian Museum Open-Access Pre-Columbian Art Collection (901 CC0 Works, 94+ 3D Models)",
        "collection_doi": "10.5281/zenodo.25389432",
        "collection_url": "https://precolumbian.com/open-access.html",
        "license": "CC0 1.0 Universal",
        "num_vessels": N,
        "rollout_resolution": f"{ROLLOUT_W}x{ROLLOUT_H}",
        "view_resolution": f"{VIEW_SIZE}x{VIEW_SIZE}",
        "vessels": sorted(prov_records, key=lambda x: x["slug"]),
        "rollout_sha256": rollout_hashes,
        "view_sha256": view_hashes,
    }
    (authoring_dir / "provenance.json").write_text(json.dumps(prov, indent=2) + "\n")
    print(f"\nWrote {tests_dir / 'gt.json'} and {authoring_dir / 'provenance.json'}")

    if args.qa_sheet is not None:
        qa_pairs.sort(key=lambda x: x[0])
        rows_im = []
        for v_id, r_id, slug, gt_az, v_img, r_img in qa_pairs:
            v_th = v_img.resize((260, 260), Image.Resampling.LANCZOS)
            r_th = r_img.convert("RGB").resize((780, 260), Image.Resampling.LANCZOS)
            draw_r = ImageDraw.Draw(r_th)
            # Draw vertical red meridian line at exact gt_azimuth_deg + +/-15 deg dashed bracket!
            xg = int(round(gt_az / 360.0 * 780))
            draw_r.line([(xg, 0), (xg, 260)], fill=(255, 45, 45), width=2)
            for off_deg in (-15.0, 15.0):
                xb = int(round(((gt_az + off_deg) % 360.0) / 360.0 * 780))
                for yy in range(0, 260, 12):
                    draw_r.line([(xb, yy), (xb, min(yy + 5, 260))], fill=(255, 210, 60), width=1)
            # Also draw vertical center tick on top/bottom of v_th to show camera central meridian
            draw_v = ImageDraw.Draw(v_th)
            draw_v.line([(130, 0), (130, 14)], fill=(255, 45, 45), width=2)
            draw_v.line([(130, 246), (130, 260)], fill=(255, 45, 45), width=2)

            row = Image.new("RGB", (260 + 780 + 16, 282), (18, 18, 22))
            row.paste(v_th, (0, 22))
            row.paste(r_th, (272, 22))
            draw = ImageDraw.Draw(row)
            draw.text((8, 4), f"{v_id} <-> {r_id} | gt_az={gt_az:.2f} deg | {slug}", fill=(240, 240, 240))
            rows_im.append(row)

        per_half = (len(rows_im) + 1) // 2
        for half in range(2):
            chunk = rows_im[half * per_half : (half + 1) * per_half]
            if not chunk:
                continue
            sh = Image.new("RGB", (chunk[0].width, sum(r.height for r in chunk)), (12, 12, 16))
            y = 0
            for r in chunk:
                sh.paste(r, (0, y)); y += r.height
            out_p = args.qa_sheet.with_name(f"{args.qa_sheet.stem}_{half + 1}{args.qa_sheet.suffix}")
            out_p.parent.mkdir(parents=True, exist_ok=True)
            sh.save(out_p, quality=92)
            print("Saved QA sheet:", out_p)


if __name__ == "__main__":
    main()
