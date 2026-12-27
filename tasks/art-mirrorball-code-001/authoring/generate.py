#!/usr/bin/env python3
"""Generate the two 1600x1200 chrome-sphere reflection photographs for art-mirrorball-code-001.

Scene: a mirror-polished chrome sphere (radius 0.080 m) at the world origin on a
checkerboard tabletop (plane y = -0.080 m); a curved white screen behind the camera
(spherical-coordinate window phi in [100,160] deg about +Z, theta in [-20,20] deg)
displays the 6-character code. Two pinhole photographs (f = 1800 px, principal
point at image centre, camera optical axis aimed at the sphere centre, camera
distance 0.300 m, elevation 25 deg, azimuths -10 and +10 deg) show the scene.
The screen is outside the direct field of view; it is visible only as a strongly
compressed reflection on the sphere near its limb.
"""
import math
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

TASK = Path(__file__).resolve().parent.parent
ASSETS = TASK / "environment" / "assets"
ASSETS.mkdir(parents=True, exist_ok=True)

W, H = 1600, 1200
F_PX = 1800.0
CX, CY = W / 2.0, H / 2.0
R = 0.08
D = 0.30
EL = math.radians(25.0)
AZ_LIST = [math.radians(-10.0), math.radians(10.0)]
CODE = "K7M4Q9"

PHI0, PHI1 = math.radians(100.0), math.radians(160.0)
TH0, TH1 = math.radians(-20.0), math.radians(20.0)

TW, TH = 1500, 520
screen = Image.new("RGB", (TW, TH), (244, 242, 236))
dr = ImageDraw.Draw(screen)
font = None
for fp in (
    r"C:\Windows\Fonts\arialbd.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
):
    if Path(fp).exists():
        font = ImageFont.truetype(fp, 260)
        break
if font is None:
    font = ImageFont.load_default(size=260)
bbox = dr.textbbox((0, 0), CODE, font=font)
tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
dr.text(((TW - tw) // 2 - bbox[0], (TH - th) // 2 - bbox[1]), CODE, fill=(16, 16, 20), font=font)
dr.rectangle([3, 3, TW - 4, TH - 4], outline=(70, 70, 76), width=8)
screen_np = np.asarray(screen).astype(np.float32) / 255.0


def sample_table(x, z):
    u = np.floor(x / 0.10).astype(np.int64)
    v = np.floor(z / 0.10).astype(np.int64)
    c = ((u + v) & 1).astype(bool)
    return np.where(c[..., None], np.array([0.62, 0.60, 0.55]), np.array([0.50, 0.48, 0.44])).astype(np.float32)


def env_color(P, rd):
    twall = np.clip((rd[:, 1] + 0.3) / 0.8, 0, 1)
    col = (np.array([0.32, 0.34, 0.38])[None, :] * (1 - twall[:, None])
           + np.array([0.78, 0.80, 0.82])[None, :] * twall[:, None]).astype(np.float32)
    down = rd[:, 1] < -1e-4
    tg = np.where(down, (-R - P[:, 1]) / np.where(down, rd[:, 1], -1.0), -1.0)
    hg = down & (tg > 0)
    if hg.any():
        gx = P[hg, 0] + tg[hg] * rd[hg, 0]
        gz = P[hg, 2] + tg[hg] * rd[hg, 2]
        col[hg] = sample_table(gx, gz)
    up = rd[:, 1] > 0.55
    col[up] = col[up] * 0.4 + np.array([0.86, 0.88, 0.90])[None, :] * 0.6
    phi = np.arctan2(rd[:, 0], rd[:, 2])
    phi = np.where(phi < -math.pi / 2, phi + 2 * math.pi, phi)
    theta = np.arcsin(np.clip(rd[:, 1], -1, 1))
    on = (phi > PHI0) & (phi < PHI1) & (theta > TH0) & (theta < TH1)
    if on.any():
        u = (phi[on] - PHI0) / (PHI1 - PHI0) * (TW - 1)
        v = (TH1 - theta[on]) / (TH1 - TH0) * (TH - 1)
        ui = np.clip(np.round(u).astype(int), 0, TW - 1)
        vi = np.clip(np.round(v).astype(int), 0, TH - 1)
        col[on] = screen_np[vi, ui]
    onf = ((phi > PHI0 - 0.03) & (phi < PHI1 + 0.03) & (theta > TH0 - 0.03)
           & (theta < TH1 + 0.03) & ~on)
    col[onf] = (0.14, 0.14, 0.16)
    return col


def camera_basis(az):
    ucam = np.array([math.sin(az) * math.cos(EL), math.sin(EL), math.cos(az) * math.cos(EL)])
    C = D * ucam
    f = -C / np.linalg.norm(C)
    r = np.cross(f, np.array([0.0, 1.0, 0.0]))
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    return C, f, r, u


def render(az):
    C, fdir, rvec, uvec = camera_basis(az)
    ss = 2
    Ws, Hs = W * ss, H * ss
    xs = (np.arange(Ws) + 0.5) / ss
    ys = (np.arange(Hs) + 0.5) / ss
    XX, YY = np.meshgrid(xs, ys)
    dirs = (fdir[None, None, :]
            + ((XX - CX) / F_PX)[..., None] * rvec[None, None, :]
            - ((YY - CY) / F_PX)[..., None] * uvec[None, None, :]).reshape(-1, 3)
    dirs /= np.linalg.norm(dirs, axis=1, keepdims=True)
    o = C
    b = dirs @ o
    c = o @ o - R * R
    disc = b * b - c
    hit = disc > 0
    t = np.where(hit, -b - np.sqrt(np.maximum(disc, 0)), -1.0)
    hit &= t > 0
    outpix = np.zeros((dirs.shape[0], 3), np.float32)
    bg_idx = np.where(~hit)[0]
    ds = dirs[bg_idx]
    col = np.zeros((ds.shape[0], 3), np.float32)
    col[:] = np.array([0.55, 0.55, 0.58])
    onwall = ds[:, 2] < -1e-4
    tz = np.where(onwall, (-1.4 - C[2]) / np.where(onwall, ds[:, 2], -1.0), -1.0)
    onwall &= tz > 0
    if onwall.any():
        wy = C[1] + tz[onwall] * ds[onwall, 1]
        g = np.clip((wy + 0.4) / 1.6, 0, 1)
        col[onwall] = (np.array([0.42, 0.43, 0.46])[None, :] * (1 - g[:, None])
                       + np.array([0.72, 0.73, 0.76])[None, :] * g[:, None])
    down = ds[:, 1] < -1e-4
    tg = np.where(down, (-R - C[1]) / np.where(down, ds[:, 1], -1.0), -1.0)
    hg = down & (tg > 0)
    if hg.any():
        gx = C[0] + tg[hg] * ds[hg, 0]
        gz = C[2] + tg[hg] * ds[hg, 2]
        tcol = sample_table(gx, gz)
        d2 = gx * gx + gz * gz
        shade = 0.30 + 0.70 * np.clip((d2 - 0.006) / 0.02, 0, 1)
        col[hg] = tcol * shade[:, None]
    outpix[bg_idx] = col
    si = np.where(hit)[0]
    P = o[None, :] + t[si, None] * dirs[si]
    n = P / R
    dvec = dirs[si]
    rd = dvec - 2 * np.sum(dvec * n, axis=1, keepdims=True) * n
    rd /= np.linalg.norm(rd, axis=1, keepdims=True)
    cs = env_color(P, rd)
    cosv = np.clip(-np.sum(dvec * n, axis=1), 0, 1)
    cs *= (0.82 + 0.18 * np.sqrt(cosv))[:, None]
    outpix[si] = cs
    img = (np.clip(outpix, 0, 1).reshape(Hs, Ws, 3) * 255 + 0.5).astype(np.uint8)
    return cv2.resize(img, (W, H), interpolation=cv2.INTER_AREA)


def main():
    for k, az in enumerate(AZ_LIST, start=1):
        img = render(az)
        Image.fromarray(img).save(ASSETS / f"mirror_{k}.png")
    print("generated 2 images in", ASSETS)


if __name__ == "__main__":
    main()