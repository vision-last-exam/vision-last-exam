"""Render the source scene using PyTorch and Pillow."""
from pathlib import Path

from geometry import geometry
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from renderer import (
    Camera,
    CompiledScene,
    MAT_BRAIDED_CABLE,
    MAT_BRUSHED_METAL,
    MAT_WOOD_TABLE,
    Scene,
    project_point,
    save_stripped_png,
)


def _load_font(size: int) -> ImageFont.FreeTypeFont:
    for path in [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ]:
        try:
            return ImageFont.truetype(path, size)
        except Exception:
            continue
    return ImageFont.load_default()


def render(out_png_path):
    width, height, seed = 2200, 1650, 10101
    curves_3d, clasp_pts, radius, _ = geometry()
    M = len(curves_3d[0])
    scene = Scene(
        light_dir=(0.42, 0.88, 0.30),
        light_color=(1.44, 1.36, 1.26),
        fill_dir=(-0.55, 0.65, -0.35),
        fill_color=(0.34, 0.38, 0.44),
        sky_top=(0.42, 0.45, 0.50),
        sky_bottom=(0.22, 0.19, 0.16),
        shadow_softness=0.030,
        shadow_samples=5,
        noise_std=0.005,
    )
    scene.planes.append((0.0, 1.0, MAT_WOOD_TABLE, (0.28, 0.20, 0.14)))

    cable_rgb = (0.11, 0.12, 0.15)
    for cid, pts in enumerate(curves_3d):
        s_acc = 0.0
        c_seed = float(cid * 1.97 + 0.3)
        for k in range(M):
            p0 = tuple(float(v) for v in pts[k])
            p1 = tuple(float(v) for v in pts[(k + 1) % M])
            seg_len = float(np.linalg.norm(pts[(k + 1) % M] - pts[k]))
            scene.capsules.append((p0, p1, radius, s_acc, s_acc + seg_len, MAT_BRAIDED_CABLE, cable_rgb, c_seed))
            s_acc += seg_len

    for cp in clasp_pts:
        scene.spheres.append(((float(cp[0]), float(cp[1]) + 0.025, float(cp[2])), radius * 1.65, MAT_BRUSHED_METAL, (0.80, 0.84, 0.90)))

    cam = Camera(pos=(0.0, 11.4, 2.7), look_at=(0.0, 0.10, 0.05), fov_y_deg=47.0)
    rgb = CompiledScene(scene).render(cam, width=width, height=height, ssaa=2, seed=seed)

    img = Image.fromarray(rgb, mode="RGB")
    draw = ImageDraw.Draw(img)
    font = _load_font(36)
    for idx, cp in enumerate(clasp_pts):
        uv = project_point(cam, (float(cp[0]), float(cp[1]) + 0.05, float(cp[2])), width, height)
        if uv is not None:
            px, py = uv
            lbl = chr(ord("A") + idx)
            r = 25
            draw.ellipse([px - r, py - r, px + r, py + r], fill=(18, 22, 30), outline=(255, 255, 255), width=3)
            bbox = draw.textbbox((0, 0), lbl, font=font)
            tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
            draw.text((px - tw / 2 - bbox[0], py - th / 2 - bbox[1]), lbl, fill=(255, 255, 255), font=font)

    save_stripped_png(np.array(img, dtype=np.uint8), out_png_path)


if __name__ == "__main__":
    render(Path("loops.png"))
