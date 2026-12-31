"""GPU-accelerated PyTorch PBR Raytracer for Vision Hard-Bench.

Supports analytic intersections with:
- Ground/ceiling planes
- Oriented bounding boxes (OBBs) with per-box material & optional UV face seams
- Capsules (for smooth braided 3D spline cables with continuous (s, theta) UVs)
- Spheres
- Tapered cups (truncated conical shells with closed top/bottom caps)

Renders with soft raytraced shadows, hemisphere ambient lighting, procedural PBR
textures (wood grain, diamond braided cable weave, terracotta ceramic, stone tile,
plaster wall, brushed metal, metallic gold), ACES filmic tone mapping, and 2x2 SSAA.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

import numpy as np
import torch
from PIL import Image

DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")

# Material IDs
MAT_WOOD_TABLE = 0
MAT_BRAIDED_CABLE = 1
MAT_BRUSHED_METAL = 2
MAT_POLY_BLOCK = 3
MAT_CERAMIC_CUP = 4
MAT_GOLD = 5
MAT_TILED_FLOOR = 6
MAT_PLASTER_WALL = 7
MAT_CEILING = 8
MAT_MARKER = 9
MAT_WOOD_OCCLUDER = 10
MAT_ORGANIC_BRONZE = 11
MAT_SEAMLESS_CONCRETE = 12
MAT_SEAMLESS_WALL = 13
MAT_GREY_STONE = 14


@dataclass
class Camera:
    pos: Tuple[float, float, float]
    look_at: Tuple[float, float, float]
    up: Tuple[float, float, float] = (0.0, 1.0, 0.0)
    fov_y_deg: float = 45.0

    def basis(self) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        pos = np.array(self.pos, dtype=np.float32)
        target = np.array(self.look_at, dtype=np.float32)
        up = np.array(self.up, dtype=np.float32)
        fwd = target - pos
        fwd = fwd / (np.linalg.norm(fwd) + 1e-8)
        right = np.cross(fwd, up)
        right = right / (np.linalg.norm(right) + 1e-8)
        cam_up = np.cross(right, fwd)
        return right, cam_up, fwd


@dataclass
class Scene:
    # Planes: (y_height, normal_y (+1 or -1), mat_id, color_rgb)
    planes: List[Tuple[float, float, int, Tuple[float, float, float]]] = field(default_factory=list)
    # Capsules: p0(3), p1(3), radius, s0, s1, mat_id, color_rgb(3), tex_seed
    capsules: List[Tuple[Tuple[float, float, float], Tuple[float, float, float], float, float, float, int, Tuple[float, float, float], float]] = field(default_factory=list)
    # Boxes (OBB): center(3), half_extents(3), rot_mat(3x3), mat_id, color_rgb(3), tex_seed
    boxes: List[Tuple[Tuple[float, float, float], Tuple[float, float, float], np.ndarray, int, Tuple[float, float, float], float]] = field(default_factory=list)
    # Spheres: center(3), radius, mat_id, color_rgb(3)
    spheres: List[Tuple[Tuple[float, float, float], float, int, Tuple[float, float, float]]] = field(default_factory=list)
    # Cups (axis-aligned vertical tapered frustum): base_center(3), r_bottom, r_top, height, mat_id, color_rgb(3), tex_seed
    cups: List[Tuple[Tuple[float, float, float], float, float, float, int, Tuple[float, float, float], float]] = field(default_factory=list)
    # Lighting
    light_dir: Tuple[float, float, float] = (0.45, 0.85, 0.35)
    light_color: Tuple[float, float, float] = (1.35, 1.28, 1.18)
    fill_dir: Tuple[float, float, float] = (-0.6, 0.55, -0.4)
    fill_color: Tuple[float, float, float] = (0.30, 0.34, 0.40)
    sky_top: Tuple[float, float, float] = (0.36, 0.39, 0.44)
    sky_bottom: Tuple[float, float, float] = (0.20, 0.18, 0.16)
    bg_color: Tuple[float, float, float] = (0.14, 0.15, 0.17)
    shadow_softness: float = 0.045
    shadow_samples: int = 4
    noise_std: float = 0.005


def _rot_identity() -> np.ndarray:
    return np.eye(3, dtype=np.float32)


def _hash3(p: torch.Tensor) -> torch.Tensor:
    # Smooth deterministic pseudo-noise in [0, 1]
    h = torch.sin(p[..., 0] * 127.1 + p[..., 1] * 311.7 + p[..., 2] * 74.7) * 43758.5453
    return h - torch.floor(h)


def _value_noise_3d(p: torch.Tensor) -> torch.Tensor:
    i = torch.floor(p)
    f = p - i
    u = f * f * (3.0 - 2.0 * f)
    def h(dx, dy, dz):
        q = i + torch.tensor([dx, dy, dz], device=p.device, dtype=p.dtype)
        return _hash3(q)
    c000 = h(0, 0, 0)
    c100 = h(1, 0, 0)
    c010 = h(0, 1, 0)
    c110 = h(1, 1, 0)
    c001 = h(0, 0, 1)
    c101 = h(1, 0, 1)
    c011 = h(0, 1, 1)
    c111 = h(1, 1, 1)
    c00 = c000 * (1.0 - u[..., 0]) + c100 * u[..., 0]
    c10 = c010 * (1.0 - u[..., 0]) + c110 * u[..., 0]
    c01 = c001 * (1.0 - u[..., 0]) + c101 * u[..., 0]
    c11 = c011 * (1.0 - u[..., 0]) + c111 * u[..., 0]
    c0 = c00 * (1.0 - u[..., 1]) + c10 * u[..., 1]
    c1 = c01 * (1.0 - u[..., 1]) + c11 * u[..., 1]
    return c0 * (1.0 - u[..., 2]) + c1 * u[..., 2]


def _fbm3(p: torch.Tensor) -> torch.Tensor:
    v = 0.55 * _value_noise_3d(p)
    v = v + 0.30 * _value_noise_3d(p * 2.03 + 13.7)
    v = v + 0.15 * _value_noise_3d(p * 4.11 + 29.1)
    return v


class CompiledScene:
    """Pre-packed GPU tensors for fast raytracing of a Scene."""

    def __init__(self, scene: Scene, device: torch.device = DEVICE):
        self.scene = scene
        self.device = device

        # Planes
        self.has_planes = len(scene.planes) > 0
        if self.has_planes:
            self.pl_y = torch.tensor([p[0] for p in scene.planes], device=device, dtype=torch.float32)
            self.pl_ny = torch.tensor([p[1] for p in scene.planes], device=device, dtype=torch.float32)
            self.pl_mat = torch.tensor([p[2] for p in scene.planes], device=device, dtype=torch.int64)
            self.pl_col = torch.tensor([p[3] for p in scene.planes], device=device, dtype=torch.float32)

        # Capsules
        self.has_capsules = len(scene.capsules) > 0
        if self.has_capsules:
            self.cap_p0 = torch.tensor([c[0] for c in scene.capsules], device=device, dtype=torch.float32)
            self.cap_p1 = torch.tensor([c[1] for c in scene.capsules], device=device, dtype=torch.float32)
            self.cap_ba = self.cap_p1 - self.cap_p0
            self.cap_baba = (self.cap_ba * self.cap_ba).sum(dim=-1).clamp(min=1e-8)
            self.cap_r = torch.tensor([c[2] for c in scene.capsules], device=device, dtype=torch.float32)
            self.cap_s0 = torch.tensor([c[3] for c in scene.capsules], device=device, dtype=torch.float32)
            self.cap_s1 = torch.tensor([c[4] for c in scene.capsules], device=device, dtype=torch.float32)
            self.cap_mat = torch.tensor([c[5] for c in scene.capsules], device=device, dtype=torch.int64)
            self.cap_col = torch.tensor([c[6] for c in scene.capsules], device=device, dtype=torch.float32)
            self.cap_seed = torch.tensor([c[7] for c in scene.capsules], device=device, dtype=torch.float32)
            # Compute orthogonal tangent basis per capsule for consistent braided UV angle
            axis = self.cap_ba / torch.sqrt(self.cap_baba).unsqueeze(-1)
            ref = torch.tensor([0.0, 1.0, 0.0], device=device, dtype=torch.float32).expand_as(axis)
            alt = torch.tensor([1.0, 0.0, 0.0], device=device, dtype=torch.float32).expand_as(axis)
            use_alt = (axis * ref).sum(dim=-1).abs() > 0.92
            ref = torch.where(use_alt.unsqueeze(-1), alt, ref)
            u_vec = torch.cross(ref, axis, dim=-1)
            u_vec = u_vec / (u_vec.norm(dim=-1, keepdim=True) + 1e-8)
            v_vec = torch.cross(axis, u_vec, dim=-1)
            self.cap_u = u_vec
            self.cap_v = v_vec

        # Boxes (OBB)
        self.has_boxes = len(scene.boxes) > 0
        if self.has_boxes:
            self.box_c = torch.tensor([b[0] for b in scene.boxes], device=device, dtype=torch.float32)
            self.box_h = torch.tensor([b[1] for b in scene.boxes], device=device, dtype=torch.float32)
            rots = np.stack([b[2].astype(np.float32) for b in scene.boxes], axis=0)  # (B, 3, 3)
            self.box_rot = torch.tensor(rots, device=device, dtype=torch.float32)  # local -> world
            self.box_rot_t = self.box_rot.transpose(1, 2).contiguous()  # world -> local
            self.box_mat = torch.tensor([b[3] for b in scene.boxes], device=device, dtype=torch.int64)
            self.box_col = torch.tensor([b[4] for b in scene.boxes], device=device, dtype=torch.float32)
            self.box_seed = torch.tensor([b[5] for b in scene.boxes], device=device, dtype=torch.float32)

        # Spheres
        self.has_spheres = len(scene.spheres) > 0
        if self.has_spheres:
            self.sph_c = torch.tensor([s[0] for s in scene.spheres], device=device, dtype=torch.float32)
            self.sph_r = torch.tensor([s[1] for s in scene.spheres], device=device, dtype=torch.float32)
            self.sph_mat = torch.tensor([s[2] for s in scene.spheres], device=device, dtype=torch.int64)
            self.sph_col = torch.tensor([s[3] for s in scene.spheres], device=device, dtype=torch.float32)

        # Cups (vertical truncated cones, wider at bottom or top, closed top disk)
        self.has_cups = len(scene.cups) > 0
        if self.has_cups:
            self.cup_base = torch.tensor([c[0] for c in scene.cups], device=device, dtype=torch.float32)
            self.cup_rb = torch.tensor([c[1] for c in scene.cups], device=device, dtype=torch.float32)
            self.cup_rt = torch.tensor([c[2] for c in scene.cups], device=device, dtype=torch.float32)
            self.cup_h = torch.tensor([c[3] for c in scene.cups], device=device, dtype=torch.float32)
            self.cup_mat = torch.tensor([c[4] for c in scene.cups], device=device, dtype=torch.int64)
            self.cup_col = torch.tensor([c[5] for c in scene.cups], device=device, dtype=torch.float32)
            self.cup_seed = torch.tensor([c[6] for c in scene.cups], device=device, dtype=torch.float32)

        ld = torch.tensor(scene.light_dir, device=device, dtype=torch.float32)
        self.light_dir = ld / (ld.norm() + 1e-8)
        self.light_col = torch.tensor(scene.light_color, device=device, dtype=torch.float32)
        fd = torch.tensor(scene.fill_dir, device=device, dtype=torch.float32)
        self.fill_dir = fd / (fd.norm() + 1e-8)
        self.fill_col = torch.tensor(scene.fill_color, device=device, dtype=torch.float32)
        self.sky_top = torch.tensor(scene.sky_top, device=device, dtype=torch.float32)
        self.sky_bottom = torch.tensor(scene.sky_bottom, device=device, dtype=torch.float32)
        self.bg_col = torch.tensor(scene.bg_color, device=device, dtype=torch.float32)

    def _intersect_all(
        self,
        ro: torch.Tensor,  # (N, 3)
        rd: torch.Tensor,  # (N, 3)
        t_max: float = 1e5,
        shadow_only: bool = False,
    ):
        N = ro.shape[0]
        INF = t_max
        best_t = torch.full((N,), INF, device=self.device, dtype=torch.float32)
        if not shadow_only:
            best_n = torch.zeros((N, 3), device=self.device, dtype=torch.float32)
            best_mat = torch.full((N,), -1, device=self.device, dtype=torch.int64)
            best_col = torch.zeros((N, 3), device=self.device, dtype=torch.float32)
            best_uv = torch.zeros((N, 4), device=self.device, dtype=torch.float32)  # (u, v, seed, aux)
        else:
            best_n = best_mat = best_col = best_uv = None

        t_min = 1e-3

        # 1. Planes
        if self.has_planes and not shadow_only:
            # ro_y + t * rd_y = pl_y
            denom = rd[:, 1:2]  # (N, 1)
            valid = denom.abs() > 1e-6
            t_pl = (self.pl_y.unsqueeze(0) - ro[:, 1:2]) / torch.where(valid, denom, torch.ones_like(denom))
            hit = valid & (t_pl > t_min) & (t_pl < INF)
            t_pl = torch.where(hit, t_pl, torch.full_like(t_pl, INF))
            min_t, idx = t_pl.min(dim=1)
            better = min_t < best_t
            if better.any():
                best_t = torch.where(better, min_t, best_t)
                n_pl = torch.zeros((N, 3), device=self.device, dtype=torch.float32)
                n_pl[:, 1] = self.pl_ny[idx]
                best_n = torch.where(better.unsqueeze(-1), n_pl, best_n)
                best_mat = torch.where(better, self.pl_mat[idx], best_mat)
                best_col = torch.where(better.unsqueeze(-1), self.pl_col[idx], best_col)

        # 2. Spheres
        if self.has_spheres:
            oc = ro.unsqueeze(1) - self.sph_c.unsqueeze(0)  # (N, S, 3)
            b = (oc * rd.unsqueeze(1)).sum(dim=-1)
            c = (oc * oc).sum(dim=-1) - (self.sph_r * self.sph_r).unsqueeze(0)
            disc = b * b - c
            valid = disc > 0.0
            sq = torch.sqrt(disc.clamp(min=0.0))
            t1 = -b - sq
            t2 = -b + sq
            t_s = torch.where(t1 > t_min, t1, t2)
            hit = valid & (t_s > t_min) & (t_s < INF)
            t_s = torch.where(hit, t_s, torch.full_like(t_s, INF))
            min_t, idx = t_s.min(dim=1)
            better = min_t < best_t
            if better.any():
                best_t = torch.where(better, min_t, best_t)
                if not shadow_only:
                    hp = ro + rd * min_t.unsqueeze(-1)
                    n_s = (hp - self.sph_c[idx]) / (self.sph_r[idx].unsqueeze(-1) + 1e-8)
                    best_n = torch.where(better.unsqueeze(-1), n_s, best_n)
                    best_mat = torch.where(better, self.sph_mat[idx], best_mat)
                    best_col = torch.where(better.unsqueeze(-1), self.sph_col[idx], best_col)

        # 3. Oriented Boxes (OBB)
        if self.has_boxes:
            B = self.box_c.shape[0]
            # Process boxes in chunks to keep peak memory tiny
            b_chunk = 64
            for b0 in range(0, B, b_chunk):
                b1 = min(B, b0 + b_chunk)
                bc = self.box_c[b0:b1]
                bh = self.box_h[b0:b1]
                brot = self.box_rot[b0:b1]
                brot_t = self.box_rot_t[b0:b1]

                # Transform ray to local box space: (N, Cb, 3)
                d_ro = ro.unsqueeze(1) - bc.unsqueeze(0)
                ro_l = torch.einsum("nbi,bij->nbj", d_ro, brot)  # brot^T @ d_ro = d_ro @ brot
                rd_l = torch.einsum("ni,bij->nbj", rd, brot)

                inv_rd = 1.0 / torch.where(rd_l.abs() > 1e-7, rd_l, torch.full_like(rd_l, 1e-7))
                t0 = (-bh.unsqueeze(0) - ro_l) * inv_rd
                t1 = (bh.unsqueeze(0) - ro_l) * inv_rd
                tmin_v = torch.minimum(t0, t1)
                tmax_v = torch.maximum(t0, t1)
                t_enter = tmin_v.max(dim=-1).values
                t_exit = tmax_v.min(dim=-1).values
                hit = (t_exit >= torch.maximum(t_enter, torch.full_like(t_enter, t_min))) & (t_enter < INF)
                t_hit = torch.where(t_enter > t_min, t_enter, t_exit)
                t_hit = torch.where(hit & (t_hit > t_min), t_hit, torch.full_like(t_hit, INF))

                min_t, loc_idx = t_hit.min(dim=1)
                better = min_t < best_t
                if better.any():
                    best_t = torch.where(better, min_t, best_t)
                    if not shadow_only:
                        g_idx = loc_idx + b0
                        # Compute local hit point for winning box
                        sel_c = self.box_c[g_idx]
                        sel_h = self.box_h[g_idx]
                        sel_rot = self.box_rot[g_idx]  # (N, 3, 3)
                        hp_w = ro + rd * min_t.unsqueeze(-1)
                        hp_l = torch.einsum("ni,nij->nj", hp_w - sel_c, sel_rot)
                        # Outward face normal in local space
                        rel = hp_l / (sel_h + 1e-8)
                        abs_rel = rel.abs()
                        max_axis = abs_rel.argmax(dim=-1)
                        n_l = torch.zeros_like(hp_l)
                        n_l.scatter_(1, max_axis.unsqueeze(-1), torch.sign(rel.gather(1, max_axis.unsqueeze(-1))))
                        # Local to world: sel_rot @ n_l
                        n_w = torch.einsum("nij,nj->ni", sel_rot, n_l)
                        # Edge proximity for subtle cube seam bevel
                        sorted_rel, _ = abs_rel.sort(dim=-1)
                        # sorted_rel[:, 1] is second largest coordinate (near 1.0 on edges)
                        edge_val = sorted_rel[:, 1]
                        best_n = torch.where(better.unsqueeze(-1), n_w, best_n)
                        best_mat = torch.where(better, self.box_mat[g_idx], best_mat)
                        best_col = torch.where(better.unsqueeze(-1), self.box_col[g_idx], best_col)
                        uv_pack = torch.stack([hp_l[:, 0], hp_l[:, 1], self.box_seed[g_idx], edge_val], dim=-1)
                        best_uv = torch.where(better.unsqueeze(-1), uv_pack, best_uv)

        # 4. Capsules (Inigo Quilez exact analytic capsule intersection)
        if self.has_capsules:
            C = self.cap_p0.shape[0]
            c_chunk = 96
            for c0 in range(0, C, c_chunk):
                c1 = min(C, c0 + c_chunk)
                pa = self.cap_p0[c0:c1]      # (Cc, 3)
                ba = self.cap_ba[c0:c1]      # (Cc, 3)
                baba = self.cap_baba[c0:c1]  # (Cc,)
                r = self.cap_r[c0:c1]        # (Cc,)

                oa = ro.unsqueeze(1) - pa.unsqueeze(0)  # (N, Cc, 3)
                bard = (ba.unsqueeze(0) * rd.unsqueeze(1)).sum(dim=-1)
                baoa = (ba.unsqueeze(0) * oa).sum(dim=-1)
                rdoa = (rd.unsqueeze(1) * oa).sum(dim=-1)
                oaoa = (oa * oa).sum(dim=-1)

                a = baba.unsqueeze(0) - bard * bard
                b = baba.unsqueeze(0) * rdoa - baoa * bard
                c = baba.unsqueeze(0) * oaoa - baoa * baoa - (r * r * baba).unsqueeze(0)
                h = b * b - a * c

                t_cap = torch.full_like(h, INF)
                # Cylinder body hits
                valid_cyl = (h >= 0.0) & (a > 1e-8)
                t_body = (-b - torch.sqrt(h.clamp(min=0.0))) / a.clamp(min=1e-8)
                y_body = baoa + t_body * bard
                in_body = valid_cyl & (y_body > 0.0) & (y_body < baba.unsqueeze(0)) & (t_body > t_min)
                t_cap = torch.where(in_body, t_body, t_cap)

                # Endcap spheres (only where body didn't hit)
                use_end = (~in_body) & valid_cyl
                if use_end.any():
                    oc_end = torch.where((y_body <= 0.0).unsqueeze(-1), oa, ro.unsqueeze(1) - self.cap_p1[c0:c1].unsqueeze(0))
                    b_e = (rd.unsqueeze(1) * oc_end).sum(dim=-1)
                    c_e = (oc_end * oc_end).sum(dim=-1) - (r * r).unsqueeze(0)
                    h_e = b_e * b_e - c_e
                    t_end = -b_e - torch.sqrt(h_e.clamp(min=0.0))
                    hit_end = use_end & (h_e > 0.0) & (t_end > t_min)
                    t_cap = torch.where(hit_end, t_end, t_cap)

                min_t, loc_idx = t_cap.min(dim=1)
                better = min_t < best_t
                if better.any():
                    best_t = torch.where(better, min_t, best_t)
                    if not shadow_only:
                        g_idx = loc_idx + c0
                        hp = ro + rd * min_t.unsqueeze(-1)
                        sel_pa = self.cap_p0[g_idx]
                        sel_ba = self.cap_ba[g_idx]
                        sel_baba = self.cap_baba[g_idx]
                        sel_r = self.cap_r[g_idx]
                        frac = (((hp - sel_pa) * sel_ba).sum(dim=-1) / sel_baba).clamp(0.0, 1.0)
                        axis_pt = sel_pa + sel_ba * frac.unsqueeze(-1)
                        n_c = (hp - axis_pt) / (sel_r.unsqueeze(-1) + 1e-8)
                        n_c = n_c / (n_c.norm(dim=-1, keepdim=True) + 1e-8)
                        s_val = self.cap_s0[g_idx] + frac * (self.cap_s1[g_idx] - self.cap_s0[g_idx])
                        u_comp = (n_c * self.cap_u[g_idx]).sum(dim=-1)
                        v_comp = (n_c * self.cap_v[g_idx]).sum(dim=-1)
                        theta = torch.atan2(v_comp, u_comp)
                        best_n = torch.where(better.unsqueeze(-1), n_c, best_n)
                        best_mat = torch.where(better, self.cap_mat[g_idx], best_mat)
                        best_col = torch.where(better.unsqueeze(-1), self.cap_col[g_idx], best_col)
                        uv_pack = torch.stack([s_val, theta, self.cap_seed[g_idx], torch.zeros_like(s_val)], dim=-1)
                        best_uv = torch.where(better.unsqueeze(-1), uv_pack, best_uv)

        # 5. Tapered Cups (vertical frustum + top cap disk)
        if self.has_cups:
            # Radius as linear function of local y in [0, h]: r(y) = rb + k * y, k = (rt - rb) / h
            base = self.cup_base  # (K, 3)
            rb = self.cup_rb
            rt = self.cup_rt
            ch = self.cup_h
            k = (rt - rb) / ch

            ox = ro[:, 0:1] - base[:, 0].unsqueeze(0)
            oy = ro[:, 1:2] - base[:, 1].unsqueeze(0)
            oz = ro[:, 2:3] - base[:, 2].unsqueeze(0)
            dx = rd[:, 0:1]
            dy = rd[:, 1:2]
            dz = rd[:, 2:3]

            # (ox + t dx)^2 + (oz + t dz)^2 = (rb + k*(oy + t dy))^2
            r0 = rb.unsqueeze(0) + k.unsqueeze(0) * oy
            kr = k.unsqueeze(0) * dy
            A = dx * dx + dz * dz - kr * kr
            B = 2.0 * (ox * dx + oz * dz - r0 * kr)
            C_q = ox * ox + oz * oz - r0 * r0
            disc = B * B - 4.0 * A * C_q
            valid = (disc >= 0.0) & (A.abs() > 1e-8)
            sq = torch.sqrt(disc.clamp(min=0.0))
            t1 = (-B - sq) / (2.0 * torch.where(A.abs() > 1e-8, A, torch.ones_like(A)))
            t2 = (-B + sq) / (2.0 * torch.where(A.abs() > 1e-8, A, torch.ones_like(A)))
            # Pick smallest valid t whose y in [0, h]
            y1 = oy + t1 * dy
            y2 = oy + t2 * dy
            ok1 = valid & (t1 > t_min) & (y1 >= 0.0) & (y1 <= ch.unsqueeze(0))
            ok2 = valid & (t2 > t_min) & (y2 >= 0.0) & (y2 <= ch.unsqueeze(0))
            t_side = torch.where(ok1, t1, torch.where(ok2, t2, torch.full_like(t1, INF)))

            # Top cap disk at y = ch
            denom_y = torch.where(dy.abs() > 1e-6, dy, torch.ones_like(dy))
            t_top = (ch.unsqueeze(0) - oy) / denom_y
            tx = ox + t_top * dx
            tz = oz + t_top * dz
            ok_top = (dy.abs() > 1e-6) & (t_top > t_min) & (tx * tx + tz * tz <= (rt * rt).unsqueeze(0))
            t_top = torch.where(ok_top, t_top, torch.full_like(t_top, INF))

            is_top = t_top < t_side
            t_cup = torch.minimum(t_side, t_top)
            min_t, idx = t_cup.min(dim=1)
            better = min_t < best_t
            if better.any():
                best_t = torch.where(better, min_t, best_t)
                if not shadow_only:
                    win_top = is_top.gather(1, idx.unsqueeze(-1)).squeeze(-1)
                    hp = ro + rd * min_t.unsqueeze(-1)
                    rel = hp - base[idx]
                    rad_xz = torch.sqrt((rel[:, 0] ** 2 + rel[:, 2] ** 2).clamp(min=1e-8))
                    # Side normal: (rx/rad, -k, rz/rad) normalized
                    sel_k = k[idx]
                    nx = rel[:, 0] / rad_xz
                    nz = rel[:, 2] / rad_xz
                    ny = -sel_k
                    n_side = torch.stack([nx, ny, nz], dim=-1)
                    n_side = n_side / (n_side.norm(dim=-1, keepdim=True) + 1e-8)
                    n_top = torch.tensor([0.0, 1.0, 0.0], device=self.device).expand_as(n_side)
                    n_cup = torch.where(win_top.unsqueeze(-1), n_top, n_side)
                    best_n = torch.where(better.unsqueeze(-1), n_cup, best_n)
                    best_mat = torch.where(better, self.cup_mat[idx], best_mat)
                    best_col = torch.where(better.unsqueeze(-1), self.cup_col[idx], best_col)
                    uv_pack = torch.stack([rel[:, 1] / (ch[idx] + 1e-8), torch.atan2(rel[:, 2], rel[:, 0]), self.cup_seed[idx], win_top.float()], dim=-1)
                    best_uv = torch.where(better.unsqueeze(-1), uv_pack, best_uv)

        return best_t, best_n, best_mat, best_col, best_uv

    def _shade(
        self,
        ro: torch.Tensor,
        rd: torch.Tensor,
        t: torch.Tensor,
        n: torch.Tensor,
        mat: torch.Tensor,
        base_col: torch.Tensor,
        uv: torch.Tensor,
    ) -> torch.Tensor:
        N = ro.shape[0]
        hit = mat >= 0
        out = self.bg_col.unsqueeze(0).expand(N, 3).clone()
        if not hit.any():
            return out

        hp = ro[hit] + rd[hit] * t[hit].unsqueeze(-1)
        nh = n[hit]
        rdh = rd[hit]
        mh = mat[hit]
        col = base_col[hit].clone()
        uvh = uv[hit]
        M = hp.shape[0]

        # Flip normal if ray hits backface
        flip = (nh * rdh).sum(dim=-1) > 0.0
        nh = torch.where(flip.unsqueeze(-1), -nh, nh)

        rough = torch.full((M,), 0.45, device=self.device)
        metallic = torch.zeros((M,), device=self.device)
        emit = torch.zeros((M, 3), device=self.device)

        # Material 0: Wood table
        m0 = mh == MAT_WOOD_TABLE
        if m0.any():
            p = hp[m0]
            # Plank lines along Z, grain along X
            plank_id = torch.floor(p[:, 2] * 1.15)
            plank_var = 0.90 + 0.16 * _hash3(torch.stack([plank_id, plank_id * 3.1, plank_id * 0.7], dim=-1))
            seam = (torch.abs((p[:, 2] * 1.15) - torch.round(p[:, 2] * 1.15)) < 0.014).float()
            warp = _fbm3(torch.stack([p[:, 0] * 0.35, p[:, 1] * 1.0, p[:, 2] * 1.6], dim=-1))
            rings = torch.sin((p[:, 2] * 9.0 + warp * 8.5 + plank_id * 1.7)) * 0.5 + 0.5
            fine = _value_noise_3d(torch.stack([p[:, 0] * 2.5, p[:, 1] * 1.0, p[:, 2] * 28.0], dim=-1))
            grain = (0.76 + 0.24 * rings) * (0.90 + 0.14 * fine) * plank_var * (1.0 - 0.45 * seam)
            col[m0] = col[m0] * grain.unsqueeze(-1)
            rough[m0] = 0.42 + 0.18 * (1.0 - rings)

        # Material 1: Braided nylon cable (criss-cross weave!)
        m1 = mh == MAT_BRAIDED_CABLE
        if m1.any():
            s = uvh[m1, 0]      # arc length along cable
            th = uvh[m1, 1]     # angle [-pi, pi]
            seed = uvh[m1, 2]
            # Diamond helix weave: two opposing helical strand sets
            f_s = 14.0
            f_th = 6.0
            u1 = s * f_s + th * f_th + seed * 3.7
            u2 = s * f_s - th * f_th + seed * 5.3
            w1 = torch.sin(u1) * 0.5 + 0.5
            w2 = torch.sin(u2) * 0.5 + 0.5
            # Over/under diamond basket pattern
            weave = torch.maximum(w1 * (0.45 + 0.55 * torch.sin(u1 * 0.5).abs()), w2 * (0.45 + 0.55 * torch.sin(u2 * 0.5).abs()))
            micro = 0.88 + 0.22 * _value_noise_3d(hp[m1] * 35.0 + seed.unsqueeze(-1))
            # Subtle specular highlight sheen on braided strands
            col[m1] = col[m1] * (0.64 + 0.52 * weave).unsqueeze(-1) * micro.unsqueeze(-1)
            rough[m1] = 0.34 + 0.28 * (1.0 - weave)

        # Material 2: Brushed metal
        m2 = mh == MAT_BRUSHED_METAL
        if m2.any():
            p = hp[m2]
            brush = _value_noise_3d(torch.stack([p[:, 0] * 45.0, p[:, 1] * 6.0, p[:, 2] * 45.0], dim=-1))
            col[m2] = col[m2] * (0.86 + 0.22 * brush).unsqueeze(-1)
            rough[m2] = 0.26 + 0.12 * brush
            metallic[m2] = 0.75

        # Material 3: Polycube machined wood/stone block with crisp bevel seam
        m3 = mh == MAT_POLY_BLOCK
        if m3.any():
            p = hp[m3]
            edge = uvh[m3, 3]  # approaches 1.0 near cube edges
            seed = uvh[m3, 2]
            # Subtle stone/birch grain so SIFT/ORB fails, while cube seams stay super readable
            n_tex = _fbm3(p * 3.8 + seed.unsqueeze(-1) * 7.1)
            fine = _value_noise_3d(p * 18.0 + seed.unsqueeze(-1) * 3.3)
            # Darken right along the cube edges (bevel groove)
            bevel = torch.clamp((edge - 0.90) / 0.10, 0.0, 1.0)
            col[m3] = col[m3] * ((0.82 + 0.26 * n_tex) * (0.93 + 0.10 * fine) * (1.0 - 0.42 * bevel)).unsqueeze(-1)
            rough[m3] = 0.40 + 0.18 * (1.0 - n_tex) + 0.2 * bevel

        # Material 4: Ceramic cup (terracotta with kiln speckle)
        m4 = mh == MAT_CERAMIC_CUP
        if m4.any():
            p = hp[m4]
            y_frac = uvh[m4, 0]
            seed = uvh[m4, 2]
            # Subtle horizontal lathe rings + fine ceramic speckle
            lathe = 0.96 + 0.05 * torch.sin(y_frac * 55.0 + seed)
            speck = _fbm3(p * 24.0 + seed.unsqueeze(-1) * 11.0)
            rim_band = (torch.abs(y_frac - 0.90) < 0.045).float()
            col[m4] = col[m4] * (0.86 + 0.22 * speck).unsqueeze(-1) * lathe.unsqueeze(-1) * (1.0 - 0.14 * rim_band).unsqueeze(-1)
            rough[m4] = 0.28 + 0.16 * speck

        # Material 5: Metallic Gold
        m5 = mh == MAT_GOLD
        if m5.any():
            rough[m5] = 0.16
            metallic[m5] = 0.92

        # Material 6: Tiled Floor (for FPV 3D maze — 1.0 unit grid tiles!)
        m6 = mh == MAT_TILED_FLOOR
        if m6.any():
            p = hp[m6]
            gx = torch.floor(p[:, 0])
            gz = torch.floor(p[:, 2])
            fx = p[:, 0] - gx
            fz = p[:, 2] - gz
            grout = ((fx < 0.04) | (fx > 0.96) | (fz < 0.04) | (fz > 0.96)).float()
            checker = ((gx.long() + gz.long()) & 1).float()
            stone = _fbm3(p * 2.8 + 4.2)
            tile_shade = (0.88 + 0.12 * checker) * (0.84 + 0.24 * stone)
            col[m6] = col[m6] * tile_shade.unsqueeze(-1) * (1.0 - 0.55 * grout).unsqueeze(-1)
            rough[m6] = 0.38 + 0.25 * grout

        # Material 7: Plaster Wall (for FPV 3D maze)
        m7 = mh == MAT_PLASTER_WALL
        if m7.any():
            p = hp[m7]
            plaster = _fbm3(p * 3.5 + 1.9)
            baseboard = (p[:, 1] < 0.14).float()
            crown = (p[:, 1] > 2.25).float()
            # Subtle vertical panel seam every 1.0 unit matching grid!
            seam_x = (torch.abs(p[:, 0] - torch.round(p[:, 0])) < 0.025).float()
            seam_z = (torch.abs(p[:, 2] - torch.round(p[:, 2])) < 0.025).float()
            seam = torch.maximum(seam_x, seam_z) * ((p[:, 1] > 0.14) & (p[:, 1] < 2.25)).float()
            col[m7] = col[m7] * (0.86 + 0.22 * plaster).unsqueeze(-1) * (1.0 - 0.20 * seam).unsqueeze(-1)
            col[m7] = torch.where(baseboard.unsqueeze(-1) > 0.5, col[m7] * 0.42, col[m7])
            col[m7] = torch.where(crown.unsqueeze(-1) > 0.5, col[m7] * 0.72, col[m7])
            rough[m7] = 0.72

        # Material 8: Ceiling (seamless smooth matte plaster — zero periodic light grid!)
        m8 = mh == MAT_CEILING
        if m8.any():
            p = hp[m8]
            tex = _fbm3(p * 1.1 + 7.3)
            col[m8] = col[m8] * (0.90 + 0.14 * tex).unsqueeze(-1)
            rough[m8] = 0.88

        # Material 9: Emissive/vivid landmark marker
        m9 = mh == MAT_MARKER
        if m9.any():
            rough[m9] = 0.25
            emit[m9] = col[m9] * 0.22

        # Material 10: Wood occluder bridge
        m10 = mh == MAT_WOOD_OCCLUDER
        if m10.any():
            p = hp[m10]
            grain = _fbm3(torch.stack([p[:, 0] * 1.5, p[:, 1] * 8.0, p[:, 2] * 8.0], dim=-1))
            col[m10] = col[m10] * (0.76 + 0.34 * grain).unsqueeze(-1)
            rough[m10] = 0.52

        # Material 11: Smooth organic cast bronze / stoneware (no flat seams, subtle patina)
        m11 = mh == MAT_ORGANIC_BRONZE
        if m11.any():
            p = hp[m11]
            seed = uvh[m11, 2]
            patina = _fbm3(p * 3.2 + seed.unsqueeze(-1) * 5.7)
            fine = _value_noise_3d(p * 16.0 + seed.unsqueeze(-1) * 2.1)
            col[m11] = col[m11] * ((0.80 + 0.30 * patina) * (0.92 + 0.14 * fine)).unsqueeze(-1)
            rough[m11] = 0.28 + 0.22 * (1.0 - patina)
            metallic[m11] = 0.42

        # Material 12: Seamless matte terrazzo/concrete floor (ZERO grid tiles or periodic lines!)
        m12 = mh == MAT_SEAMLESS_CONCRETE
        if m12.any():
            p = hp[m12]
            macro = _fbm3(p * 0.55 + 3.1)
            micro = _fbm3(p * 4.7 + 9.4)
            speck = _value_noise_3d(p * 26.0 + 1.3)
            col[m12] = col[m12] * ((0.84 + 0.22 * macro) * (0.90 + 0.16 * micro) * (0.93 + 0.12 * speck)).unsqueeze(-1)
            rough[m12] = 0.55 + 0.18 * (1.0 - micro)

        # Material 13: Seamless matte plaster wall with RANDOMIZED per-wall baseboard & ZERO crown line!
        m13 = mh == MAT_SEAMLESS_WALL
        if m13.any():
            p = hp[m13]
            seed = uvh[m13, 2]
            plaster = _fbm3(p * 1.4 + 2.7)
            fine = _value_noise_3d(p * 9.5 + 5.1)
            # Random baseboard height per wall in [0.05, 0.34]m so it cannot be used as a global height ruler!
            bb_h = 0.05 + 0.29 * _hash3(torch.stack([seed, seed * 2.3, seed * 0.7], dim=-1))
            baseboard = (p[:, 1] < bb_h).float()
            col[m13] = col[m13] * ((0.85 + 0.22 * plaster) * (0.94 + 0.10 * fine)).unsqueeze(-1)
            col[m13] = torch.where(baseboard.unsqueeze(-1) > 0.5, col[m13] * 0.44, col[m13])
            rough[m13] = 0.76

        # Material 14: Pure achromatic greyscale speckled stone (R == G == B everywhere!)
        m14 = mh == MAT_GREY_STONE
        if m14.any():
            p = hp[m14]
            n1 = _fbm3(p * 1.8 + 4.1)
            n2 = _value_noise_3d(p * 14.0 + 2.9)
            g_val = (0.76 + 0.34 * n1) * (0.90 + 0.18 * n2)
            col[m14] = col[m14] * g_val.unsqueeze(-1)
            rough[m14] = 0.46 + 0.20 * (1.0 - n1)

        # Soft Shadow Rays toward primary key light
        n_samples = max(1, self.scene.shadow_samples)
        soft = self.scene.shadow_softness
        # Orthonormal basis around light_dir
        ld = self.light_dir
        ref = torch.tensor([0.0, 0.0, 1.0], device=self.device) if abs(ld[2].item()) < 0.9 else torch.tensor([1.0, 0.0, 0.0], device=self.device)
        lt = torch.cross(ld, ref, dim=0)
        lt = lt / (lt.norm() + 1e-8)
        lb = torch.cross(ld, lt, dim=0)

        shadow_acc = torch.zeros((M,), device=self.device)
        s_orig = hp + nh * 4e-3
        # Deterministic stratified disk offsets
        angles = torch.linspace(0.0, 2.0 * math.pi * (1.0 - 1.0 / n_samples), n_samples, device=self.device)
        # Per-pixel pseudo-random rotation angle for smooth penumbra
        pix_ang = _hash3(hp * 193.7) * (2.0 * math.pi)
        for k_i in range(n_samples):
            rad_k = soft * math.sqrt((k_i + 0.5) / n_samples) if n_samples > 1 else 0.0
            ang = angles[k_i] + pix_ang
            s_dir = ld.unsqueeze(0) + (rad_k * torch.cos(ang)).unsqueeze(-1) * lt.unsqueeze(0) + (rad_k * torch.sin(ang)).unsqueeze(-1) * lb.unsqueeze(0)
            s_dir = s_dir / (s_dir.norm(dim=-1, keepdim=True) + 1e-8)
            st, _, _, _, _ = self._intersect_all(s_orig, s_dir, t_max=25.0, shadow_only=True)
            vis = (st >= 24.9).float()
            shadow_acc += vis
        shadow = shadow_acc / float(n_samples)

        # Short-range Ambient Occlusion (2 upward hemisphere rays)
        ao_acc = torch.zeros((M,), device=self.device)
        # Tangent frame around normal nh
        up_ref = torch.tensor([0.0, 1.0, 0.0], device=self.device).expand_as(nh)
        alt_ref = torch.tensor([1.0, 0.0, 0.0], device=self.device).expand_as(nh)
        use_alt = (nh * up_ref).sum(dim=-1).abs() > 0.92
        n_ref = torch.where(use_alt.unsqueeze(-1), alt_ref, up_ref)
        nt = torch.cross(n_ref, nh, dim=-1)
        nt = nt / (nt.norm(dim=-1, keepdim=True) + 1e-8)
        nb = torch.cross(nh, nt, dim=-1)
        ao_dist = 0.35
        for ao_i in range(2):
            a_ang = pix_ang + ao_i * math.pi + 0.7
            ao_dir = 0.72 * nh + 0.55 * (torch.cos(a_ang).unsqueeze(-1) * nt + torch.sin(a_ang).unsqueeze(-1) * nb)
            ao_dir = ao_dir / (ao_dir.norm(dim=-1, keepdim=True) + 1e-8)
            at, _, _, _, _ = self._intersect_all(s_orig, ao_dir, t_max=ao_dist, shadow_only=True)
            # Closer blocker = darker AO
            ao_acc += torch.clamp(at / ao_dist, 0.18, 1.0)
        ao = ao_acc * 0.5

        # Cook-Torrance / Blinn-Phong PBR shading
        v_dir = -rdh
        ndotl = (nh * self.light_dir.unsqueeze(0)).sum(dim=-1).clamp(min=0.0)
        ndotfill = (nh * self.fill_dir.unsqueeze(0)).sum(dim=-1).clamp(min=0.0)

        h_key = self.light_dir.unsqueeze(0) + v_dir
        h_key = h_key / (h_key.norm(dim=-1, keepdim=True) + 1e-8)
        ndoth = (nh * h_key).sum(dim=-1).clamp(min=0.0)
        shininess = (2.0 / (rough.clamp(min=0.06) ** 4) - 2.0).clamp(min=4.0, max=512.0)
        spec_norm = (shininess + 2.0) / 8.0
        spec_key = spec_norm * (ndoth ** shininess) * ndotl * shadow

        # Fresnel Schlick
        f0 = torch.lerp(torch.full_like(col, 0.04), col, metallic.unsqueeze(-1))
        ndotv = (nh * v_dir).sum(dim=-1).clamp(min=0.0)
        fresnel = f0 + (1.0 - f0) * ((1.0 - ndotv).clamp(min=0.0) ** 5).unsqueeze(-1)

        diff_col = col * (1.0 - metallic.unsqueeze(-1))
        direct = diff_col * (ndotl * shadow).unsqueeze(-1) * self.light_col.unsqueeze(0)
        direct = direct + fresnel * spec_key.unsqueeze(-1) * self.light_col.unsqueeze(0) * 0.45
        fill = diff_col * ndotfill.unsqueeze(-1) * self.fill_col.unsqueeze(0) * (0.35 + 0.65 * ao.unsqueeze(-1))

        # Hemisphere ambient
        hemi_w = (nh[:, 1] * 0.5 + 0.5).clamp(0.0, 1.0).unsqueeze(-1)
        ambient_light = self.sky_bottom.unsqueeze(0) * (1.0 - hemi_w) + self.sky_top.unsqueeze(0) * hemi_w
        ambient = diff_col * ambient_light * ao.unsqueeze(-1)
        # Metallic env reflection hint
        refl_dir = rdh - 2.0 * (rdh * nh).sum(dim=-1, keepdim=True) * nh
        refl_w = (refl_dir[:, 1] * 0.5 + 0.5).clamp(0.0, 1.0).unsqueeze(-1)
        env_refl = (self.sky_bottom.unsqueeze(0) * (1.0 - refl_w) + self.sky_top.unsqueeze(0) * refl_w) * 1.4
        metal_env = fresnel * env_refl * metallic.unsqueeze(-1) * ao.unsqueeze(-1)

        radiance = direct + fill + ambient + metal_env + emit
        out[hit] = radiance
        return out

    @torch.no_grad()
    def render(
        self,
        camera: Camera,
        width: int,
        height: int,
        ssaa: int = 2,
        seed: int = 0,
    ) -> np.ndarray:
        """Render the scene to an (H, W, 3) uint8 RGB numpy array."""
        right, cam_up, fwd = camera.basis()
        aspect = float(width) / float(height)
        half_h = math.tan(math.radians(camera.fov_y_deg) * 0.5)
        half_w = half_h * aspect

        W_s = width * ssaa
        H_s = height * ssaa

        # Pixel coordinates in [-1, 1]
        xs = (torch.arange(W_s, device=self.device, dtype=torch.float32) + 0.5) / W_s * 2.0 - 1.0
        ys = 1.0 - (torch.arange(H_s, device=self.device, dtype=torch.float32) + 0.5) / H_s * 2.0
        grid_y, grid_x = torch.meshgrid(ys, xs, indexing="ij")

        pos_t = torch.tensor(camera.pos, device=self.device, dtype=torch.float32)
        right_t = torch.tensor(right, device=self.device, dtype=torch.float32)
        up_t = torch.tensor(cam_up, device=self.device, dtype=torch.float32)
        fwd_t = torch.tensor(fwd, device=self.device, dtype=torch.float32)

        gx_flat = grid_x.reshape(-1)
        gy_flat = grid_y.reshape(-1)
        total = gx_flat.shape[0]
        img_flat = torch.empty((total, 3), device=self.device, dtype=torch.float32)

        chunk = 131072
        for i0 in range(0, total, chunk):
            i1 = min(total, i0 + chunk)
            u = gx_flat[i0:i1].unsqueeze(-1) * half_w
            v = gy_flat[i0:i1].unsqueeze(-1) * half_h
            rd = fwd_t.unsqueeze(0) + u * right_t.unsqueeze(0) + v * up_t.unsqueeze(0)
            rd = rd / (rd.norm(dim=-1, keepdim=True) + 1e-8)
            ro = pos_t.unsqueeze(0).expand_as(rd)
            t, n, mat, col, uv = self._intersect_all(ro, rd, t_max=1e4, shadow_only=False)
            img_flat[i0:i1] = self._shade(ro, rd, t, n, mat, col, uv)

        img = img_flat.reshape(H_s, W_s, 3)
        if ssaa > 1:
            img = img.reshape(height, ssaa, width, ssaa, 3).mean(dim=(1, 3))

        # ACES Filmic Tone Mapping
        a, b, c, d, e = 2.51, 0.03, 2.43, 0.59, 0.14
        img = ((img * (a * img + b)) / (img * (c * img + d) + e)).clamp(0.0, 1.0)
        # sRGB gamma
        img = img.pow(1.0 / 2.2)

        # Subtle deterministic camera sensor grain
        if self.scene.noise_std > 0.0:
            gen = torch.Generator(device=self.device)
            gen.manual_seed(seed + 1337)
            noise = torch.randn(img.shape, generator=gen, device=self.device, dtype=torch.float32) * self.scene.noise_std
            img = (img + noise).clamp(0.0, 1.0)

        return (img * 255.0 + 0.5).clamp(0, 255).to(torch.uint8).cpu().numpy()


def project_point(camera: Camera, point: Tuple[float, float, float], width: int, height: int) -> Optional[Tuple[float, float]]:
    """Project a 3D world point to 2D pixel coordinates (x, y) for clean 2D labels/callouts."""
    right, cam_up, fwd = camera.basis()
    pos = np.array(camera.pos, dtype=np.float64)
    p = np.array(point, dtype=np.float64) - pos
    z = float(np.dot(p, fwd))
    if z <= 1e-4:
        return None
    x_cam = float(np.dot(p, right))
    y_cam = float(np.dot(p, cam_up))
    half_h = math.tan(math.radians(camera.fov_y_deg) * 0.5)
    half_w = half_h * (float(width) / float(height))
    ndc_x = x_cam / (z * half_w)
    ndc_y = y_cam / (z * half_h)
    px = (ndc_x * 0.5 + 0.5) * width
    py = (0.5 - ndc_y * 0.5) * height
    return (px, py)


def save_stripped_png(rgb_array: np.ndarray, path: str) -> None:
    """Save RGB numpy array as PNG without any EXIF or text metadata."""
    img = Image.fromarray(rgb_array, mode="RGB")
    img.save(path, format="PNG")
